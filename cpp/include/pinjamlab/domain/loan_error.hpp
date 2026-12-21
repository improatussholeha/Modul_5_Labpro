#ifndef PINJAMLAB_DOMAIN_LOAN_ERROR_HPP
#define PINJAMLAB_DOMAIN_LOAN_ERROR_HPP

// Pure domain module: no console output, no file streams, no SQL.

#include <stdexcept>
#include <string>

namespace pinjamlab::domain {

class LoanError : public std::runtime_error {
public:
    explicit LoanError(const std::string& msg) : std::runtime_error(msg) {}
};

class UnknownMember : public LoanError {
    std::string memberId_;
public:
    explicit UnknownMember(std::string memberId)
        : LoanError("Unknown member: " + memberId), memberId_(std::move(memberId)) {}
    [[nodiscard]] const std::string& memberId() const noexcept { return memberId_; }
};

class QuotaExceeded : public LoanError {
    int active_, limit_;
public:
    QuotaExceeded(int active, int limit)
        : LoanError("Loan quota exceeded: " + std::to_string(active) +
                    " active, limit " + std::to_string(limit)),
          active_(active), limit_(limit) {}
    [[nodiscard]] int active() const noexcept { return active_; }
    [[nodiscard]] int limit() const noexcept { return limit_; }
};

}  // namespace pinjamlab::domain

#endif  // PINJAMLAB_DOMAIN_LOAN_ERROR_HPP
