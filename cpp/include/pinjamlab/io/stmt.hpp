#ifndef PINJAMLAB_IO_STMT_HPP
#define PINJAMLAB_IO_STMT_HPP

// Module 3's RAII, applied to a prepared statement: the constructor
// PREPAREs, the destructor FINALIZEs -- on every exit path, including one
// where sqlite3_step throws partway through. Without this, an exception
// thrown between prepare and finalize leaks the statement, and SQLite will
// refuse to close the database at shutdown while a statement is still open:
// the leak becomes a visible failure much later, far from its cause.

#include "sqlite3.h"

#include <stdexcept>
#include <string>

namespace pinjamlab::io {

class Stmt {
    sqlite3_stmt* st_{nullptr};

public:
    Stmt(sqlite3* db, const std::string& sql) {
        if (sqlite3_prepare_v2(db, sql.c_str(), -1, &st_, nullptr) != SQLITE_OK) {
            throw std::runtime_error(sqlite3_errmsg(db));  // 1. PREPARE
        }
    }

    Stmt(const Stmt&) = delete;  // one owner only -- two guards, one statement
    Stmt& operator=(const Stmt&) = delete;

    ~Stmt() noexcept { sqlite3_finalize(st_); }  // 4. FINALIZE

    [[nodiscard]] sqlite3_stmt* get() const noexcept { return st_; }

    // Binds a text parameter as DATA -- SQLITE_TRANSIENT tells SQLite to
    // copy the string, because the caller's std::string may be destroyed
    // before this statement finishes. SQLITE_STATIC would be a promise
    // about lifetime the caller usually cannot keep.
    void bindText(int index, const std::string& value) {
        if (sqlite3_bind_text(st_, index, value.c_str(), -1, SQLITE_TRANSIENT) != SQLITE_OK) {
            throw std::runtime_error("bind failed at index " + std::to_string(index));
        }
    }

    void bindInt(int index, int value) {
        if (sqlite3_bind_int(st_, index, value) != SQLITE_OK) {
            throw std::runtime_error("bind failed at index " + std::to_string(index));
        }
    }

    // Returns true while there is a row (SQLITE_ROW); false at SQLITE_DONE.
    // Throws on any other result, so a real error cannot masquerade as "no
    // more rows".
    [[nodiscard]] bool step() {
        const int rc = sqlite3_step(st_);
        if (rc == SQLITE_ROW) return true;
        if (rc == SQLITE_DONE) return false;
        throw std::runtime_error("step failed: " + std::string(sqlite3_errstr(rc)));
    }

    [[nodiscard]] std::string columnText(int col) const {
        const unsigned char* text = sqlite3_column_text(st_, col);
        return text ? reinterpret_cast<const char*>(text) : "";
    }

    [[nodiscard]] int columnInt(int col) const { return sqlite3_column_int(st_, col); }
};

}  // namespace pinjamlab::io

#endif  // PINJAMLAB_IO_STMT_HPP
