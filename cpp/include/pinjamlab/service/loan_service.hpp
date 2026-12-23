#ifndef PINJAMLAB_SERVICE_LOAN_SERVICE_HPP
#define PINJAMLAB_SERVICE_LOAN_SERVICE_HPP

// Orchestration only: reads the member's quota from the database via the
// DAO, applies the SAME business rule Modules 3-4 used, and persists
// through LoanDao instead of an in-memory vector -- this is Module 5's
// "wire the DAO behind the service, change nothing above it" (worked
// example, Step 4). The quota rule itself is byte-identical in spirit to
// Module 3's Member::recordLoan().

#include "pinjamlab/domain/loan.hpp"
#include "pinjamlab/domain/loan_error.hpp"
#include "pinjamlab/io/loan_dao.hpp"

#include <string>
#include <unordered_map>

namespace pinjamlab::service {

struct MemberQuota {
    int maxLoans;
};

class LoanService {
public:
    LoanService(io::LoanDao& dao, std::unordered_map<std::string, MemberQuota> roster)
        : dao_(dao), roster_(std::move(roster)), nextId_(dao.nextLoanId()) {}

    [[nodiscard]] domain::Loan borrow(const std::string& tag, const std::string& memberId, int days) {
        auto it = roster_.find(memberId);
        if (it == roster_.end()) throw domain::UnknownMember(memberId);

        // ACTIVE loan count, from the database -- not a count of every row
        // ever inserted. This is the correct version of the worked
        // example's Step 3 "known bug" (which counted ALL loans including
        // returned ones); Lab 1's prediction exercise is to spot that bug
        // in the STARTER, not to ship it in the reference.
        const int active = static_cast<int>(dao_.findByMember(memberId).size());
        if (active >= it->second.maxLoans) {
            throw domain::QuotaExceeded(active, it->second.maxLoans);
        }

        domain::Loan loan("L-" + std::to_string(nextId_++), tag, memberId, days);
        dao_.save(loan);
        return loan;
    }

private:
    io::LoanDao& dao_;
    std::unordered_map<std::string, MemberQuota> roster_;
    int nextId_;
};

}  // namespace pinjamlab::service

#endif  // PINJAMLAB_SERVICE_LOAN_SERVICE_HPP
