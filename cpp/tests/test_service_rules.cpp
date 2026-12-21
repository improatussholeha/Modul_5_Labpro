// The five fixed service-level rules, each arranged-acted-asserted, each
// with its own fresh database -- Lab 2.4's requirement, satisfied for the
// rules the starter itself must already prove.

#include "mini_catch.hpp"
#include "pinjamlab/io/db.hpp"
#include "pinjamlab/io/loan_dao.hpp"
#include "pinjamlab/service/loan_service.hpp"

using namespace pinjamlab;

static io::Db freshDb() {
    io::Db db(":memory:");
    db.execScript(io::readFile("sample-data/schema.sql"));
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-002','Latitude',50000,'AVAILABLE')");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-003','ProBook',50000,'AVAILABLE')");
    return db;
}

TEST_CASE("Rule 1: a successful borrow is persisted through the DAO") {
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    service::LoanService svc(dao, {{"M-101", {2}}});

    const auto loan = svc.borrow("LP-001", "M-101", 7);

    REQUIRE(loan.tag() == "LP-001");
    REQUIRE(dao.findByMember("M-101").size() == 1);  // really landed in SQLite
}

TEST_CASE("Rule 2: an unknown member is refused before touching the DAO") {
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    service::LoanService svc(dao, {{"M-101", {2}}});

    REQUIRE_THROWS_AS((void)svc.borrow("LP-001", "M-404", 7), domain::UnknownMember);
    REQUIRE(dao.findByMember("M-404").empty());  // nothing was written
}

TEST_CASE("Rule 3: quota is enforced from the ACTUAL row count, not a cache") {
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    service::LoanService svc(dao, {{"M-101", {2}}});

    (void)svc.borrow("LP-001", "M-101", 7);
    (void)svc.borrow("LP-002", "M-101", 7);
    REQUIRE_THROWS_AS((void)svc.borrow("LP-003", "M-101", 7), domain::QuotaExceeded);
}

TEST_CASE("Rule 4: quota is read fresh from the database on every call") {
    // The correct fix for the worked example's Step 3 "known bug": count
    // ACTIVE rows via the real query, not a running total kept in memory.
    // This test would fail against the buggy version described in the
    // module text, which is exactly the point of Lab 1's prediction.
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    service::LoanService svc(dao, {{"M-101", {2}}});

    (void)svc.borrow("LP-001", "M-101", 7);
    (void)svc.borrow("LP-002", "M-101", 7);
    // A THIRD loan service instance, sharing the same database, sees the
    // same two rows -- because the count comes from SQLite, not from
    // whichever LoanService object happens to be asking.
    service::LoanService svc2(dao, {{"M-101", {2}}});
    REQUIRE_THROWS_AS((void)svc2.borrow("LP-003", "M-101", 7), domain::QuotaExceeded);
}

TEST_CASE("Rule 5: QuotaExceeded carries the numbers a handler can use") {
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    service::LoanService svc(dao, {{"M-101", {2}}});
    (void)svc.borrow("LP-001", "M-101", 7);
    (void)svc.borrow("LP-002", "M-101", 7);

    try {
        (void)svc.borrow("LP-003", "M-101", 7);
        REQUIRE(false);
    } catch (const domain::QuotaExceeded& e) {
        REQUIRE(e.active() == 2);
        REQUIRE(e.limit() == 2);
    }
}

int main() { return test_runner::runAll(); }
