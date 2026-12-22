#include "tobedb_extension.hpp"

#include "shakespearean_dialect.hpp"
#include "duckdb/main/config.hpp"
#include "duckdb/main/extension/extension_loader.hpp"

namespace duckdb {

static void LoadInternal(ExtensionLoader &loader) {
	auto &config = DBConfig::GetConfig(loader.GetDatabaseInstance());
	DialectExtension::Register(config, make_shared_ptr<ShakespeareanDialect>());
}

void TobedbExtension::Load(ExtensionLoader &loader) {
	LoadInternal(loader);
}

std::string TobedbExtension::Name() {
	return "tobedb";
}

std::string TobedbExtension::Version() const {
#ifdef EXT_VERSION_TOBEDB
	return EXT_VERSION_TOBEDB;
#else
	return "";
#endif
}

} // namespace duckdb

extern "C" {

DUCKDB_CPP_EXTENSION_ENTRY(tobedb, loader) {
	duckdb::LoadInternal(loader);
}
}
