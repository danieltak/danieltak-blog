// SPDX-License-Identifier: GPL-2.0-or-later
#include "connector_socket.hpp"

#include <linux/cn_proc.h>
#include <linux/connector.h>
#include <linux/netlink.h>

#include <array>
#include <csignal>
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <string_view>
#include <system_error>
#include <unordered_map>

namespace {

volatile std::sig_atomic_t stop_requested = 0;

extern "C" void request_stop(int)
{
    stop_requested = 1;
}

constexpr cb_id process_id{CN_IDX_PROC, CN_VAL_PROC};

std::uint32_t event_mask(std::string_view list)
{
    if (list == "all") {
        return static_cast<std::uint32_t>(PROC_EVENT_ALL);
    }

    const std::unordered_map<std::string_view, std::uint32_t> names{
        {"fork", PROC_EVENT_FORK},       {"exec", PROC_EVENT_EXEC},
        {"uid", PROC_EVENT_UID},         {"gid", PROC_EVENT_GID},
        {"sid", PROC_EVENT_SID},         {"ptrace", PROC_EVENT_PTRACE},
        {"comm", PROC_EVENT_COMM},       {"coredump", PROC_EVENT_COREDUMP},
        {"exit", PROC_EVENT_EXIT},
        {"nonzero-exit", PROC_EVENT_NONZERO_EXIT},
    };

    std::uint32_t result = 0;
    std::stringstream stream{std::string(list)};
    std::string name;
    while (std::getline(stream, name, ',')) {
        const auto found = names.find(name);
        if (found == names.end()) {
            throw std::runtime_error("evento desconhecido: " + name);
        }
        result |= found->second;
    }
    if (result == 0) {
        throw std::runtime_error("a lista de eventos não pode ser vazia");
    }
    return result;
}

void change_subscription(int fd, proc_cn_mcast_op operation,
                         std::uint32_t mask, bool legacy,
                         std::uint32_t sequence)
{
    if (legacy) {
        connector::send_message(fd, process_id, sequence, operation);
        return;
    }

    proc_input input{};
    input.mcast_op = operation;
    input.event_type = static_cast<proc_cn_event>(mask);
    connector::send_message(fd, process_id, sequence, input);
}

void print_event(const proc_event& event)
{
    const double seconds = static_cast<double>(event.timestamp_ns) / 1'000'000'000.0;
    std::cout << "cpu=" << event.cpu << " t=" << seconds << "s ";

    switch (event.what) {
    case PROC_EVENT_NONE:
        std::cout << "ack err=" << event.event_data.ack.err;
        break;
    case PROC_EVENT_FORK:
        std::cout << "fork parent=" << event.event_data.fork.parent_tgid
                  << " thread=" << event.event_data.fork.parent_pid
                  << " child=" << event.event_data.fork.child_tgid
                  << " child-thread=" << event.event_data.fork.child_pid;
        break;
    case PROC_EVENT_EXEC:
        std::cout << "exec pid=" << event.event_data.exec.process_tgid
                  << " thread=" << event.event_data.exec.process_pid;
        break;
    case PROC_EVENT_UID:
        std::cout << "uid pid=" << event.event_data.id.process_tgid
                  << " ruid=" << event.event_data.id.r.ruid
                  << " euid=" << event.event_data.id.e.euid;
        break;
    case PROC_EVENT_GID:
        std::cout << "gid pid=" << event.event_data.id.process_tgid
                  << " rgid=" << event.event_data.id.r.rgid
                  << " egid=" << event.event_data.id.e.egid;
        break;
    case PROC_EVENT_SID:
        std::cout << "sid pid=" << event.event_data.sid.process_tgid;
        break;
    case PROC_EVENT_PTRACE:
        std::cout << "ptrace pid=" << event.event_data.ptrace.process_tgid
                  << " tracer=" << event.event_data.ptrace.tracer_tgid;
        break;
    case PROC_EVENT_COMM:
        std::cout << "comm pid=" << event.event_data.comm.process_tgid
                  << " name=" << event.event_data.comm.comm;
        break;
    case PROC_EVENT_COREDUMP:
        std::cout << "coredump pid=" << event.event_data.coredump.process_tgid
                  << " parent=" << event.event_data.coredump.parent_tgid;
        break;
    case PROC_EVENT_EXIT:
        std::cout << "exit pid=" << event.event_data.exit.process_tgid
                  << " code=" << event.event_data.exit.exit_code
                  << " signal=" << event.event_data.exit.exit_signal
                  << " parent=" << event.event_data.exit.parent_tgid;
        break;
    default:
        std::cout << "evento=0x" << std::hex
                  << static_cast<std::uint32_t>(event.what) << std::dec;
        break;
    }
    std::cout << '\n';
}

void receive_events(int fd)
{
    std::array<std::byte, 256 * 1024> buffer{};
    std::unordered_map<std::uint32_t, std::uint32_t> last_sequence;

    while (stop_requested == 0) {
        std::size_t size = 0;
        try {
            size = connector::receive_datagram(fd, buffer);
        } catch (const std::system_error& error) {
            if (error.code().value() == EINTR && stop_requested != 0) {
                break;
            }
            if (error.code().value() == ENOBUFS) {
                std::cerr << "aviso: eventos perdidos (ENOBUFS); reconcilie com /proc\n";
                continue;
            }
            throw;
        }

        std::uint32_t remaining = static_cast<std::uint32_t>(size);
        for (auto* nlh = reinterpret_cast<nlmsghdr*>(buffer.data());
             NLMSG_OK(nlh, remaining); nlh = NLMSG_NEXT(nlh, remaining)) {
            if (nlh->nlmsg_type == NLMSG_ERROR) {
                const auto* error = reinterpret_cast<const nlmsgerr*>(NLMSG_DATA(nlh));
                if (error->error != 0) {
                    throw std::system_error(-error->error, std::generic_category(),
                                            "resposta NLMSG_ERROR");
                }
                continue;
            }
            if (nlh->nlmsg_type != NLMSG_DONE) {
                continue;
            }

            const cn_msg* message = connector::connector_payload(nlh);
            if (message == nullptr || message->id.idx != CN_IDX_PROC ||
                message->id.val != CN_VAL_PROC ||
                message->len < sizeof(proc_event)) {
                continue;
            }

            const auto* event = reinterpret_cast<const proc_event*>(message->data);
            if (event->what != PROC_EVENT_NONE) {
                const auto found = last_sequence.find(event->cpu);
                if (found != last_sequence.end() &&
                    message->seq != found->second + 1U) {
                    std::cerr << "aviso: lacuna de sequência na CPU " << event->cpu
                              << " (esperado " << found->second + 1U
                              << ", recebido " << message->seq << ")\n";
                }
                last_sequence[event->cpu] = message->seq;
            }
            print_event(*event);
        }
    }
}

} // namespace

int main(int argc, char* argv[])
{
    try {
        std::uint32_t mask = static_cast<std::uint32_t>(PROC_EVENT_ALL);
        bool legacy = false;

        for (int i = 1; i < argc; ++i) {
            const std::string_view argument(argv[i]);
            if (argument == "--legacy") {
                legacy = true;
            } else if (argument == "--events" && i + 1 < argc) {
                mask = event_mask(argv[++i]);
            } else {
                throw std::runtime_error(
                    "uso: proc_events [--events all|fork,exec,exit,...] [--legacy]");
            }
        }

        if (legacy && mask != static_cast<std::uint32_t>(PROC_EVENT_ALL)) {
            throw std::runtime_error("--legacy não suporta filtragem por evento");
        }

        struct sigaction action {};
        action.sa_handler = request_stop;
        sigemptyset(&action.sa_mask);
        action.sa_flags = 0; // recvmsg() deve retornar EINTR para encerrar o laço.
        if (sigaction(SIGINT, &action, nullptr) < 0 ||
            sigaction(SIGTERM, &action, nullptr) < 0) {
            throw std::system_error(errno, std::generic_category(), "sigaction");
        }

        auto socket = connector::open_socket(CN_IDX_PROC);
        change_subscription(socket.get(), PROC_CN_MCAST_LISTEN, mask, legacy, 1);

        std::cout << "Escutando eventos de processo; pressione Ctrl+C para encerrar.\n";
        receive_events(socket.get());

        change_subscription(socket.get(), PROC_CN_MCAST_IGNORE, mask, legacy, 2);
        return EXIT_SUCCESS;
    } catch (const std::exception& error) {
        std::cerr << "erro: " << error.what() << '\n';
        return EXIT_FAILURE;
    }
}
