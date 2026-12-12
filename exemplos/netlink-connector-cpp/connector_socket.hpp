// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <linux/connector.h>
#include <linux/netlink.h>

#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <span>
#include <stdexcept>
#include <string>
#include <system_error>
#include <vector>

#include <sys/socket.h>
#include <unistd.h>

namespace connector {

// NETLINK_CONNECTOR is part of the Linux UAPI, but older libc header sets do
// not always expose the symbolic name.
inline constexpr int netlink_connector = 11;

class unique_fd {
public:
    explicit unique_fd(int fd = -1) noexcept : fd_(fd) {}

    ~unique_fd()
    {
        if (fd_ >= 0) {
            ::close(fd_);
        }
    }

    unique_fd(const unique_fd&) = delete;
    unique_fd& operator=(const unique_fd&) = delete;

    unique_fd(unique_fd&& other) noexcept : fd_(other.release()) {}

    unique_fd& operator=(unique_fd&& other) noexcept
    {
        if (this != &other) {
            if (fd_ >= 0) {
                ::close(fd_);
            }
            fd_ = other.release();
        }
        return *this;
    }

    [[nodiscard]] int get() const noexcept { return fd_; }

private:
    [[nodiscard]] int release() noexcept
    {
        const int result = fd_;
        fd_ = -1;
        return result;
    }

    int fd_;
};

inline unique_fd open_socket(std::uint32_t multicast_group)
{
    const int raw_fd = ::socket(AF_NETLINK, SOCK_DGRAM | SOCK_CLOEXEC,
                                netlink_connector);
    if (raw_fd < 0) {
        throw std::system_error(errno, std::generic_category(), "socket(AF_NETLINK)");
    }

    unique_fd fd(raw_fd);

    int receive_buffer = 1 << 20;
    if (::setsockopt(fd.get(), SOL_SOCKET, SO_RCVBUF, &receive_buffer,
                     sizeof(receive_buffer)) < 0) {
        throw std::system_error(errno, std::generic_category(),
                                "setsockopt(SO_RCVBUF)");
    }

    sockaddr_nl local{};
    local.nl_family = AF_NETLINK;
    local.nl_pid = 0;      // O kernel escolhe um port ID livre.
    local.nl_groups = 0;   // A inscrição é explícita logo abaixo.

    if (::bind(fd.get(), reinterpret_cast<sockaddr*>(&local), sizeof(local)) < 0) {
        throw std::system_error(errno, std::generic_category(), "bind(AF_NETLINK)");
    }

    if (multicast_group != 0 &&
        ::setsockopt(fd.get(), SOL_NETLINK, NETLINK_ADD_MEMBERSHIP,
                     &multicast_group, sizeof(multicast_group)) < 0) {
        throw std::system_error(errno, std::generic_category(),
                                "setsockopt(NETLINK_ADD_MEMBERSHIP)");
    }

    return fd;
}

template <typename Payload>
void send_message(int fd, cb_id id, std::uint32_t sequence,
                  const Payload& payload)
{
    const std::size_t connector_size = sizeof(cn_msg) + sizeof(Payload);
    std::vector<std::byte> bytes(NLMSG_SPACE(connector_size));

    auto* nlh = reinterpret_cast<nlmsghdr*>(bytes.data());
    nlh->nlmsg_len = static_cast<std::uint32_t>(NLMSG_LENGTH(connector_size));
    nlh->nlmsg_type = NLMSG_DONE;
    nlh->nlmsg_flags = 0;
    nlh->nlmsg_seq = sequence;
    nlh->nlmsg_pid = 0;

    auto* message = reinterpret_cast<cn_msg*>(NLMSG_DATA(nlh));
    message->id = id;
    message->seq = sequence;
    message->ack = 0;
    message->len = static_cast<std::uint16_t>(sizeof(Payload));
    message->flags = 0;
    std::memcpy(message->data, &payload, sizeof(Payload));

    sockaddr_nl kernel{};
    kernel.nl_family = AF_NETLINK;
    kernel.nl_pid = 0;
    kernel.nl_groups = 0;

    const auto sent = ::sendto(fd, bytes.data(), nlh->nlmsg_len, 0,
                               reinterpret_cast<sockaddr*>(&kernel),
                               sizeof(kernel));
    if (sent < 0) {
        throw std::system_error(errno, std::generic_category(), "sendto(AF_NETLINK)");
    }
    if (static_cast<std::size_t>(sent) != nlh->nlmsg_len) {
        throw std::runtime_error("sendto(AF_NETLINK) enviou um datagrama parcial");
    }
}

inline void send_empty_message(int fd, cb_id id, std::uint32_t sequence)
{
    const std::size_t connector_size = sizeof(cn_msg);
    std::vector<std::byte> bytes(NLMSG_SPACE(connector_size));

    auto* nlh = reinterpret_cast<nlmsghdr*>(bytes.data());
    nlh->nlmsg_len = static_cast<std::uint32_t>(NLMSG_LENGTH(connector_size));
    nlh->nlmsg_type = NLMSG_DONE;
    nlh->nlmsg_flags = 0;
    nlh->nlmsg_seq = sequence;
    nlh->nlmsg_pid = 0;

    auto* message = reinterpret_cast<cn_msg*>(NLMSG_DATA(nlh));
    message->id = id;
    message->seq = sequence;
    message->ack = 0;
    message->len = 0;
    message->flags = 0;

    sockaddr_nl kernel{};
    kernel.nl_family = AF_NETLINK;

    const auto sent = ::sendto(fd, bytes.data(), nlh->nlmsg_len, 0,
                               reinterpret_cast<sockaddr*>(&kernel),
                               sizeof(kernel));
    if (sent < 0) {
        throw std::system_error(errno, std::generic_category(), "sendto(AF_NETLINK)");
    }
}

inline std::size_t receive_datagram(int fd, std::span<std::byte> buffer)
{
    sockaddr_nl peer{};
    iovec iov{
        .iov_base = buffer.data(),
        .iov_len = buffer.size(),
    };
    msghdr message{};
    message.msg_name = &peer;
    message.msg_namelen = sizeof(peer);
    message.msg_iov = &iov;
    message.msg_iovlen = 1;

    const auto received = ::recvmsg(fd, &message, 0);
    if (received < 0) {
        throw std::system_error(errno, std::generic_category(), "recvmsg(AF_NETLINK)");
    }
    if ((message.msg_flags & MSG_TRUNC) != 0) {
        throw std::runtime_error("datagrama Netlink truncado; aumente o buffer de leitura");
    }
    if (peer.nl_family != AF_NETLINK || peer.nl_pid != 0) {
        throw std::runtime_error("datagrama Connector não foi enviado pelo kernel");
    }
    return static_cast<std::size_t>(received);
}

inline const cn_msg* connector_payload(const nlmsghdr* nlh)
{
    if (nlh->nlmsg_len < NLMSG_LENGTH(sizeof(cn_msg))) {
        return nullptr;
    }

    const auto* message = reinterpret_cast<const cn_msg*>(NLMSG_DATA(nlh));
    const std::size_t available = nlh->nlmsg_len - NLMSG_HDRLEN - sizeof(cn_msg);
    if (message->len > available) {
        return nullptr;
    }
    return message;
}

} // namespace connector
