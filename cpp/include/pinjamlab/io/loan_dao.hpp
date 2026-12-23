#ifndef PINJAMLAB_IO_LOAN_DAO_HPP
#define PINJAMLAB_IO_LOAN_DAO_HPP

// The DAO: every query below is parameterized, and save() runs inside a
// transaction. findByMemberVulnerable() exists ONLY as the exploit target
// for test_injection.cpp -- it is never called from anywhere else in this
// tree, exactly as a real vulnerable method would sit unnoticed until
// someone (Lab 2.2) deliberately attacks it.

#include "pinjamlab/domain/loan.hpp"
#include "pinjamlab/io/db.hpp"
#include "pinjamlab/io/stmt.hpp"

#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace pinjamlab::io {

class LoanDao {
    sqlite3* db_;  // owned by a Db RAII wrapper elsewhere, not here

public:
    explicit LoanDao(sqlite3* db) : db_(db) {}

    // Runs inside a transaction: the insert either fully happens or fully
    // does not. A single INSERT does not strictly need BEGIN/COMMIT to be
    // atomic in SQLite, but every write in this DAO goes through the same
    // transactional shape so a future multi-statement save() (Module 5's
    // "all of it or none of it") costs nothing to add.
    void save(const domain::Loan& loan) {
    Db_exec(db_, "BEGIN;");
    try {
        Stmt st(db_, "INSERT INTO loans (loan_id, tag, member_id, days) "
                     "VALUES (?, ?, ?, ?)");
        st.bindText(1, loan.id());
        st.bindText(2, loan.tag());
        st.bindText(3, loan.memberId());
        st.bindInt(4, loan.days());
        (void)st.step();

        Db_exec(db_, "COMMIT;");
    } catch (...) {
        Db_exec(db_, "ROLLBACK;");
        throw;
    }
}
    // The SQL is a COMPILE-TIME CONSTANT. No user value is ever concatenated
    // into it -- memberId arrives as DATA through bindText, never as text
    // the parser sees.
    [[nodiscard]] int nextLoanId() {
        Stmt st(db_,
            "SELECT COALESCE(MAX(CAST(SUBSTR(loan_id, 3) AS INTEGER)), 0) "
            "FROM loans WHERE loan_id GLOB 'L-[0-9]*'"
        );
        if (st.step()) {
            return st.columnInt(0) + 1;
        }
        return 1;
    }
    [[nodiscard]] std::vector<domain::Loan> findByMember(const std::string& memberId) {
        Stmt st(db_, "SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = ?");
        st.bindText(1, memberId);
        return collect(st);
    }
       // Finds loans whose equipment currently has the requested state.
    [[nodiscard]] std::vector<domain::Loan> findByEquipmentState(
        const std::string& state
    ) {
        Stmt st(db_,
            "SELECT l.loan_id, l.tag, l.member_id, l.days "
            "FROM loans l "
            "JOIN equipment e ON l.tag = e.tag "
            "WHERE e.state = ? "
            "ORDER BY l.loan_id ASC"
        );
        st.bindText(1, state);
        return collect(st);
    }
    // THE SEEDED VULNERABILITY (Lab 2.2's exploit target): memberId is
    // concatenated directly into the SQL text. Never called from save(),
    // findByMember(), or anywhere in service/ -- only from the injection
    // test and the exploit-inputs.txt capture, exactly as a real forgotten
    // vulnerable code path would sit unreferenced until attacked.
    [[nodiscard]] std::vector<domain::Loan> findByMemberVulnerable(const std::string& memberId) {
    Stmt st(
        db_,
        "SELECT loan_id, tag, member_id, days FROM loans WHERE member_id = ?"
    );
    st.bindText(1, memberId);
    return collect(st);
}

private:
    static void Db_exec(sqlite3* db, const std::string& sql) {
        char* errMsg = nullptr;
        if (sqlite3_exec(db, sql.c_str(), nullptr, nullptr, &errMsg) != SQLITE_OK) {
            std::string msg = errMsg ? errMsg : "unknown error";
            sqlite3_free(errMsg);
            throw std::runtime_error("exec failed: " + msg);
        }
    }

    [[nodiscard]] static std::vector<domain::Loan> collect(Stmt& st) {
        std::vector<domain::Loan> out;
        while (st.step()) {
            out.emplace_back(st.columnText(0), st.columnText(1),
                              st.columnText(2), st.columnInt(3));
        }
        return out;
    }
};

}  // namespace pinjamlab::io

#endif  // PINJAMLAB_IO_LOAN_DAO_HPP
