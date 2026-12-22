#pragma once

#include "duckdb/common/string.hpp"

namespace duckdb {

struct ShakespeareanText {
	//! Folds upper and lower case, so that PRITHEE, Prithee and prithee are the same word
	static string NormalizeWord(const string &text);
};

} // namespace duckdb
