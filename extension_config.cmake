# This file is included by DuckDB's build system. It specifies which extension to load

# Extension from this repo
duckdb_extension_load(tobedb
    SOURCE_DIR ${CMAKE_CURRENT_LIST_DIR}
    LOAD_TESTS
)

# Build it into the DuckDB shell as well, so that it does not need to be loaded there
duckdb_extension_statically_link(tobedb)

# Like the regular shell, support autocomplete
duckdb_extension_load(autocomplete)
duckdb_extension_statically_link(autocomplete)

# Let the shell colour the words of the active dialect, and end a statement on EXEUNT. The patch is applied to the
# duckdb folder. A copy is kept there, so that a newer version of the patch can replace it.
set(TOBEDB_PATCH "${CMAKE_CURRENT_LIST_DIR}/patches/shell.patch")
set(TOBEDB_APPLIED_PATCH "${CMAKE_CURRENT_LIST_DIR}/patches/.applied.patch")
find_package(Git QUIET)
function(tobedb_git_apply RESULT)
    execute_process(
        COMMAND ${GIT_EXECUTABLE} apply --ignore-whitespace ${ARGN}
        WORKING_DIRECTORY "${CMAKE_SOURCE_DIR}"
        RESULT_VARIABLE STATUS
        OUTPUT_QUIET ERROR_QUIET
    )
    if(STATUS EQUAL 0)
        set(${RESULT} TRUE PARENT_SCOPE)
    else()
        set(${RESULT} FALSE PARENT_SCOPE)
    endif()
endfunction()
if(GIT_FOUND)
    tobedb_git_apply(TOBEDB_PATCH_PRESENT --reverse --check "${TOBEDB_PATCH}")
    if(NOT TOBEDB_PATCH_PRESENT)
        if(EXISTS "${TOBEDB_APPLIED_PATCH}")
            tobedb_git_apply(TOBEDB_OLD_PATCH_REMOVED --reverse "${TOBEDB_APPLIED_PATCH}")
        endif()
        tobedb_git_apply(TOBEDB_PATCH_PRESENT "${TOBEDB_PATCH}")
    endif()
    if(TOBEDB_PATCH_PRESENT)
        configure_file("${TOBEDB_PATCH}" "${TOBEDB_APPLIED_PATCH}" COPYONLY)
    else()
        message(WARNING "Could not apply ${TOBEDB_PATCH}, so the shell will lack its support for Shakespearean. "
                        "To start afresh, run: git -C duckdb checkout . && git -C duckdb clean -fd tools/shell")
    endif()
endif()
