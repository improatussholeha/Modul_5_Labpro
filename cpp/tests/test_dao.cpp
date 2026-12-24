// One behaviour per TEST_CASE, fresh in-memory database each -- the cardinal
// rule of Module 5's own testing section: a shared mutable database is the
// one defect that makes a whole suite untrustworthy.

#include "mini_catch.hpp"
#include "pinjamlab/io/db.hpp"
#include "pinjamlab/io/loan_dao.hpp"

using namespace pinjamlab;

// Each test gets its OWN in-memory database. Nothing is shared, so no test
// can depend on another having run first.
static io::Db freshDb() {
    io::Db db(":memory:");
    db.execScript(io::readFile("sample-data/schema.sql"));
    return db;
}

TEST_CASE("save() then findByMember() returns exactly that member's loans") {
    io::Db db = freshDb();                                   // arrange
    io::LoanDao dao(db.get());
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-102','Budi',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('PR-014','Epson',35000,'AVAILABLE')");

    dao.save({"L-001", "LP-001", "M-101", 7});
    dao.save({"L-002", "PR-014", "M-102", 3});

    const auto found = dao.findByMember("M-101");            // act

    REQUIRE(found.size() == 1);                              // assert
    REQUIRE(found[0].id() == "L-001");
}

TEST_CASE("findByMember for a member with no loans returns empty") {
    io::Db db = freshDb();
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    io::LoanDao dao(db.get());
    REQUIRE(dao.findByMember("M-101").empty());
}

TEST_CASE("the FK constraint rejects a loan for a non-existent member") {
    io::Db db = freshDb();
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    io::LoanDao dao(db.get());
    // PRAGMA foreign_keys=ON in Db's constructor is what makes this throw --
    // the trap named in the worked example: forget the PRAGMA and this
    // insert would silently succeed with a dangling member_id.
    REQUIRE_THROWS_AS(dao.save({"L-001", "LP-001", "GHOST", 7}), std::runtime_error);
}

TEST_CASE("the FK constraint rejects a loan for a non-existent tag") {
    io::Db db = freshDb();
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    io::LoanDao dao(db.get());
    REQUIRE_THROWS_AS(dao.save({"L-001", "GHOST-TAG", "M-101", 7}), std::runtime_error);
}

TEST_CASE("the CHECK(days > 0) constraint rejects a non-positive duration") {
    io::Db db = freshDb();
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    io::LoanDao dao(db.get());
    REQUIRE_THROWS_AS(dao.save({"L-001", "LP-001", "M-101", 0}), std::runtime_error);
}

TEST_CASE("save() is transactional: a failed insert leaves no partial row") {
    io::Db db = freshDb();
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
    io::LoanDao dao(db.get());

    try {
        dao.save({"L-001", "LP-001", "M-101", -3});  // violates CHECK(days>0)
    } catch (const std::runtime_error&) {
        // expected
    }
    REQUIRE(dao.findByMember("M-101").empty());  // the rollback actually ran
}
TEST_CASE("findByEquipmentState returns only loans for matching equipment state") {
    io::Db db = freshDb();

    db.exec("INSERT INTO members (member_id, name, max_loans) "
            "VALUES ('M-101','Ayu',3)");

    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'LOANED')");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-002','Dell',45000,'AVAILABLE')");

    io::LoanDao dao(db.get());
    dao.save({"L-001", "LP-001", "M-101", 7});
    dao.save({"L-002", "LP-002", "M-101", 3});

    const auto found = dao.findByEquipmentState("LOANED");

    REQUIRE(found.size() == 1);
    REQUIRE(found[0].id() == "L-001");
}

TEST_CASE("findByEquipmentState returns empty when no equipment matches") {
    io::Db db = freshDb();

    io::LoanDao dao(db.get());

    REQUIRE(dao.findByEquipmentState("REPAIR").empty());
}

TEST_CASE("findByEquipmentState treats input as data, not SQL") {
    io::Db db = freshDb();

    db.exec("INSERT INTO members (member_id, name, max_loans) "
            "VALUES ('M-101','Ayu',2)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'LOANED')");

    io::LoanDao dao(db.get());
    dao.save({"L-001", "LP-001", "M-101", 7});

    REQUIRE(dao.findByEquipmentState("LOANED' OR '1'='1").empty());
}

TEST_CASE("equipment accepts AVAILABLE state") {
    // Arrange
    io::Db db = freshDb();

    // Act
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-101','ThinkPad',50000,'AVAILABLE')");

    // Assert
    sqlite3_stmt* stmt = nullptr;
    REQUIRE(sqlite3_prepare_v2(
        db.get(),
        "SELECT state FROM equipment WHERE tag = 'LP-101'",
        -1, &stmt, nullptr
    ) == SQLITE_OK);

    REQUIRE(sqlite3_step(stmt) == SQLITE_ROW);
    REQUIRE(std::string(
        reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0))
    ) == "AVAILABLE");

    sqlite3_finalize(stmt);
}


TEST_CASE("equipment accepts LOANED state") {
    // Arrange
    io::Db db = freshDb();

    // Act
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-102','Dell',45000,'LOANED')");

    // Assert
    sqlite3_stmt* stmt = nullptr;
    REQUIRE(sqlite3_prepare_v2(
        db.get(),
        "SELECT state FROM equipment WHERE tag = 'LP-102'",
        -1, &stmt, nullptr
    ) == SQLITE_OK);

    REQUIRE(sqlite3_step(stmt) == SQLITE_ROW);
    REQUIRE(std::string(
        reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0))
    ) == "LOANED");

    sqlite3_finalize(stmt);
}

TEST_CASE("equipment accepts REPAIR state") {
    // Arrange
    io::Db db = freshDb();

    // Act
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-103','Asus',40000,'REPAIR')");

    // Assert
    sqlite3_stmt* stmt = nullptr;
    REQUIRE(sqlite3_prepare_v2(
        db.get(),
        "SELECT state FROM equipment WHERE tag = 'LP-103'",
        -1, &stmt, nullptr
    ) == SQLITE_OK);

    REQUIRE(sqlite3_step(stmt) == SQLITE_ROW);
    REQUIRE(std::string(
        reinterpret_cast<const char*>(sqlite3_column_text(stmt, 0))
    ) == "REPAIR");

    sqlite3_finalize(stmt);
}

TEST_CASE("equipment rejects an invalid state") {
    // Arrange
    io::Db db = freshDb();

    // Act and Assert
    REQUIRE_THROWS_AS(
        db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
                "VALUES ('LP-104','Acer',35000,'BROKEN')"),
        std::runtime_error
    );
}

TEST_CASE("findByEquipmentState returns loans ordered by loan_id") {
    io::Db db = freshDb();

    db.exec("INSERT INTO members (member_id, name, max_loans) "
            "VALUES ('M-101','Ayu',3)");

    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'LOANED')");

    io::LoanDao dao(db.get());

    dao.save({"L-003", "LP-001", "M-101", 7});
    dao.save({"L-001", "LP-001", "M-101", 5});
    dao.save({"L-002", "LP-001", "M-101", 3});

    const auto found = dao.findByEquipmentState("LOANED");

    REQUIRE(found.size() == 3);
    REQUIRE(found[0].id() == "L-001");
    REQUIRE(found[1].id() == "L-002");
    REQUIRE(found[2].id() == "L-003");
}


// Lab 1.3: original query tests, using the same values as the Python suite.
static void seedMinDaysCase(io::Db& db) {
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',3)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'LOANED')");
}

TEST_CASE("findByMemberAndMinDays threshold 10 returns one 13-day loan") {
    io::Db db = freshDb();
    seedMinDaysCase(db);
    io::LoanDao dao(db.get());
    dao.save({"L-012", "LP-001", "M-101", 7});
    dao.save({"L-024", "LP-001", "M-101", 13});

    const auto found = dao.findByMemberAndMinDays("M-101", 10);
    REQUIRE(found.size() == 1);
    REQUIRE(found[0].id() == "L-024");
    REQUIRE(found[0].days() == 13);
}

TEST_CASE("findByMemberAndMinDays threshold 7 returns two loans ordered by days") {
    io::Db db = freshDb();
    seedMinDaysCase(db);
    io::LoanDao dao(db.get());
    dao.save({"L-012", "LP-001", "M-101", 7});
    dao.save({"L-024", "LP-001", "M-101", 13});

    const auto found = dao.findByMemberAndMinDays("M-101", 7);
    REQUIRE(found.size() == 2);
    REQUIRE(found[0].id() == "L-024");
    REQUIRE(found[1].id() == "L-012");
}

TEST_CASE("findByMemberAndMinDays threshold 14 returns empty") {
    io::Db db = freshDb();
    seedMinDaysCase(db);
    io::LoanDao dao(db.get());
    dao.save({"L-012", "LP-001", "M-101", 7});
    dao.save({"L-024", "LP-001", "M-101", 13});

    REQUIRE(dao.findByMemberAndMinDays("M-101", 14).empty());
}

// Lab 1.4: three additional tests for the next-loan-ID rule.
static void seedNextIdReferences(io::Db& db) {
    db.exec("INSERT INTO members (member_id, name, max_loans) VALUES ('M-101','Ayu',5)");
    db.exec("INSERT INTO equipment (tag, model, daily_fine, state) "
            "VALUES ('LP-001','ThinkPad',50000,'AVAILABLE')");
}

TEST_CASE("nextLoanId is 1 when there are no loans") {
    io::Db db = freshDb();
    io::LoanDao dao(db.get());
    REQUIRE(dao.nextLoanId() == 1);
}

TEST_CASE("nextLoanId is 4 after L-001 through L-003") {
    io::Db db = freshDb();
    seedNextIdReferences(db);
    io::LoanDao dao(db.get());
    dao.save({"L-001", "LP-001", "M-101", 1});
    dao.save({"L-002", "LP-001", "M-101", 2});
    dao.save({"L-003", "LP-001", "M-101", 3});
    REQUIRE(dao.nextLoanId() == 4);
}

TEST_CASE("nextLoanId is 101 when the highest existing ID is L-100") {
    io::Db db = freshDb();
    seedNextIdReferences(db);
    io::LoanDao dao(db.get());
    dao.save({"L-009", "LP-001", "M-101", 1});
    dao.save({"L-100", "LP-001", "M-101", 2});
    REQUIRE(dao.nextLoanId() == 101);
}

int main() { return test_runner::runAll(); }
