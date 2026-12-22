#include "shakespearean_text.hpp"

#include "duckdb/common/string_util.hpp"

namespace duckdb {

string ShakespeareanText::NormalizeWord(const string &text) {
	return StringUtil::Lower(text);
}

} // namespace duckdb
