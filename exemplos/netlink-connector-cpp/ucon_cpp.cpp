// SPDX-License-Identifier: GPL-2.0-or-later
#include "connector_socket.hpp"

#include <linux/connector.h>
#include <linux/netlink.h>

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <span>
#include <string_view>

namespace {

constexpr std::uint32_t test_index = CN_NETLINK_USERS + 3;
constexpr std::uint32_t test_value = 0x456;
constexpr std::uint32_t test_notification_value = test_value + 1;
constexpr cb_id test_id{test_index, test_value};

void print_message(const cn_msg& message)
{
    std::cout << "id={" << message.id.idx << ',' << message.id.val << "}"
              << " seq=" << message.seq << " ack=" << message.ack
              << " len=" << message.len;

    if (message.len != 0) {
        const auto* text = reinterpret_cast<const char*>(message.data);
        const auto text_size = strnlen(text, message.len);
        std::cout << " payload=\"" << std::string_view(text, text_size) << '"';
    }
    std::cout << '\n';
}

void listen(int fd)
{
    std::array<std::byte, 64 * 1024> buffer{};

    for (;;) {
        const std::size_t size = connector::receive_datagram(fd, buffer);
        std::uint32_t remaining = static_cast<std::uint32_t>(size);

        for (auto* nlh = reinterpret_cast<nlmsghdr*>(buffer.data());
             NLMSG_OK(nlh, remaining); nlh = NLMSG_NEXT(nlh, remaining)) {
            if (nlh->nlmsg_type == NLMSG_ERROR) {
                const auto* error = reinterpret_cast<const nlmsgerr*>(NLMSG_DATA(nlh));
                throw std::system_error(-error->error, std::generic_category(),
                                        "resposta NLMSG_ERROR");
            }
            if (nlh->nlmsg_type != NLMSG_DONE) {
                continue;
            }

            const cn_msg* message = connector::connector_payload(nlh);
            if (message == nullptr) {
                std::cerr << "Mensagem Connector inválida ou truncada\n";
                continue;
            }
            if (message->id.idx == test_index &&
                (message->id.val == test_value ||
                 message->id.val == test_notification_value)) {
                print_message(*message);
            }
        }
    }
}

} // namespace

int main(int argc, char* argv[])
{
    try {
        bool send = false;
        unsigned int count = 1;

        if (argc >= 2 && std::string_view(argv[1]) == "--send") {
            send = true;
            if (argc == 3) {
                count = static_cast<unsigned int>(std::stoul(argv[2]));
            } else if (argc > 3) {
                throw std::runtime_error("uso: ucon_cpp [--send [quantidade]]");
            }
        } else if (argc != 1) {
            throw std::runtime_error("uso: ucon_cpp [--send [quantidade]]");
        }

        auto socket = connector::open_socket(test_index);

        if (send) {
            for (unsigned int i = 0; i < count; ++i) {
                connector::send_empty_message(socket.get(), test_id, i);
            }
            std::cout << count << " mensagem(ns) enviada(s) para {"
                      << test_index << ',' << test_value << "}\n";
            return EXIT_SUCCESS;
        }

        std::cout << "Escutando o cn_test em {" << test_index << ','
                  << test_value << "}; pressione Ctrl+C para encerrar.\n";
        listen(socket.get());
    } catch (const std::exception& error) {
        std::cerr << "erro: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}
