#ifndef PINJAMLAB_IO_DB_HPP
#define PINJAMLAB_IO_DB_HPP

// RAII handle over sqlite3*. The constructor opens (and enables foreign
// keys, which SQLite disables by default PER CONNECTION -- forgetting this
// line makes every REFERENCES in schema.sql silently decorative); the
// destructor closes on every exit path, including the throwing one.

#include "sqlite3.h"

#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>

namespace pinjamlab::io {

class Db {
    sqlite3* db_{nullptr};

public:
    explicit Db(const std::string& path) {
        if (sqlite3_open(path.c_str(), &db_) != SQLITE_OK) {
            const std::string msg = sqlite3_errmsg(db_);
            sqlite3_close(db_);  // open() allocates a handle even on failure
            throw std::runtime_error("cannot open " + path + ": " + msg);
        }
        exec("PRAGMA foreign_keys = ON;");  // per connection -- never omit
    }

    Db(const Db&) = delete;
    Db& operator=(const Db&) = delete;
    Db(Db&& other) noexcept : db_(other.db_) { other.db_ = nullptr; }
    Db& operator=(Db&& other) noexcept {
        if (this != &other) {
            sqlite3_close(db_);
            db_ = other.db_;
            other.db_ = nullptr;
        }
        return *this;
    }

    ~Db() noexcept { sqlite3_close(db_); }  // runs on every exit path

    [[nodiscard]] sqlite3* get() const noexcept { return db_; }

    void exec(const std::string& sql) {
        char* errMsg = nullptr;
        if (sqlite3_exec(db_, sql.c_str(), nullptr, nullptr, &errMsg) != SQLITE_OK) {
            std::string msg = errMsg ? errMsg : "unknown error";
            sqlite3_free(errMsg);
            throw std::runtime_error("exec failed: " + msg);
        }
    }

    void execScript(const std::string& sql) { exec(sql); }
};

inline std::string readFile(const std::string& path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot open: " + path);
    std::ostringstream ss;
    ss << in.rdbuf();
    return ss.str();
}

}  // namespace pinjamlab::io

#endif  // PINJAMLAB_IO_DB_HPP
