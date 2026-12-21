// The regression test for the seeded exploit. This is the test worth
// copying into every project: it does not test a feature, it tests that a
// repaired vulnerability STAYS repaired.

#include "mini_catch.hpp"
#include "pinjamlab/io/db.hpp"
#include "pinjamlab/io/loan_dao.hpp"

using namespace pinjamlab;

static io::Db seededDb() {
    io::Db db(":memory:");
    db.execScript(io::readFile("sample-data/schema.sql"));
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-102','Budi',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    io::LoanDao dao(db.get());
    dao.save({"L-001", "LP-001", "M-101", 7});
    dao.save({"L-002", "LP-001", "M-102", 3});
    return db;
}

TEST_CASE("the vulnerable method IS exploitable -- proves the attack is real") {
    io::Db db = seededDb();
    io::LoanDao dao(db.get());
    // Demonstrates the vulnerability exists, so the next test's fix means
    // something. Without this, "the fix works" would be unfalsifiable.
    const auto leaked = dao.findByMemberVulnerable("M-101' OR '1'='1");
    REQUIRE(leaked.size() == 2);  // every loan in the table, not just M-101's
}

TEST_CASE("findByMember is not vulnerable to injection") {
    io::Db db = seededDb();
    io::LoanDao dao(db.get());

    // The exploit string is treated as a literal member id, matching nobody.
    const auto found = dao.findByMember("M-101' OR '1'='1");

    REQUIRE(found.empty());  // fails loudly if someone reverts the fix
}

TEST_CASE("findByMember still returns the real member's loans normally") {
    io::Db db = seededDb();
    io::LoanDao dao(db.get());
    REQUIRE(dao.findByMember("M-101").size() == 1);
    REQUIRE(dao.findByMember("M-102").size() == 1);
}

TEST_CASE("a schema-destroying payload is also inert against findByMember") {
    io::Db db = seededDb();
    io::LoanDao dao(db.get());
    REQUIRE(dao.findByMember("'; DROP TABLE loans; --").empty());
    // If the table had actually been dropped, this next call would throw.
    REQUIRE(dao.findByMember("M-101").size() == 1);
}

int main() { return test_runner::runAll(); }
