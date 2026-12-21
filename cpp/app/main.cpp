// PinjamLab Module 5: a tiny CLI over the real, on-disk database. Run with
// no arguments to print every member's active-loan count; run with three
// arguments (tag memberId days) to attempt a borrow through LoanService,
// exactly the call test_service_rules.cpp exercises against an in-memory
// database. The database path comes from PINJAMLAB_DB_PATH, defaulting to
// pinjamlab.db in the current directory (see .env.example).

#include "pinjamlab/domain/loan_error.hpp"
#include "pinjamlab/io/db.hpp"
#include "pinjamlab/io/loan_dao.hpp"
#include "pinjamlab/io/stmt.hpp"
#include "pinjamlab/service/loan_service.hpp"

#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <string>
#include <unordered_map>

using pinjamlab::domain::LoanError;
using pinjamlab::io::Db;
using pinjamlab::io::LoanDao;
using pinjamlab::io::readFile;
using pinjamlab::io::Stmt;
using pinjamlab::service::LoanService;
using pinjamlab::service::MemberQuota;

namespace {

std::unordered_map<std::string, MemberQuota> loadRoster(sqlite3* raw) {
    std::unordered_map<std::string, MemberQuota> roster;
    Stmt st(raw, "SELECT member_id, max_loans FROM members");
    while (st.step()) {
        roster[st.columnText(0)] = MemberQuota{st.columnInt(1)};
    }
    return roster;
}

void printSummary(sqlite3* raw) {
    Stmt st(raw,
        "SELECT m.member_id, m.name, m.max_loans, COUNT(l.loan_id) "
        "FROM members m LEFT JOIN loans l ON l.member_id = m.member_id "
        "GROUP BY m.member_id ORDER BY m.member_id");
    std::cout << "member_id  name                 active/limit\n";
    while (st.step()) {
        std::cout << st.columnText(0) << "  " << st.columnText(1)
                   << "  " << st.columnInt(3) << "/" << st.columnInt(2) << "\n";
    }
}

}  // namespace

int main(int argc, char** argv) {
    const char* envPath = std::getenv("PINJAMLAB_DB_PATH");
    const std::string dbPath = envPath ? envPath : "pinjamlab.db";

    const bool isNew = !std::filesystem::exists(dbPath);
    Db db(dbPath);
    if (isNew) {
        db.execScript(readFile("sample-data/schema.sql"));
        db.execScript(readFile("sample-data/sample-data.sql"));
        std::cout << "Built " << dbPath << " from schema.sql + sample-data.sql\n";
    }

    if (argc == 1) {
        printSummary(db.get());
        return 0;
    }

    if (argc != 4) {
        std::cerr << "usage: " << argv[0] << " [tag memberId days]\n";
        return 2;
    }

    LoanDao dao(db.get());
    LoanService service(dao, loadRoster(db.get()));
    try {
        auto loan = service.borrow(argv[1], argv[2], std::stoi(argv[3]));
        std::cout << "OK: " << loan.id() << " -- " << loan.tag()
                   << " to " << loan.memberId() << " for " << loan.days() << " day(s)\n";
        return 0;
    } catch (const LoanError& e) {
        std::cout << "REFUSED: " << e.what() << "\n";
        return 1;
    }
}
