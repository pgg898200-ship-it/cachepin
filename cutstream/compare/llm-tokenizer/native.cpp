#include "cutstream.hpp"

struct Span { size_t start, end; };

extern "C" cutstream::Plan* cut_plan(size_t count) {
    std::vector<std::string> patterns;
    for (size_t i = 0; i < count; ++i)
        patterns.push_back("<|stop_sequence_" + std::to_string(i) + "|>");
    return new cutstream::Plan(std::move(patterns));
}

extern "C" Span cut_find(const cutstream::Plan* plan, const char* text, size_t len) {
    cutstream::Cursor cursor;
    const auto result = plan->feed(cursor, {text, len});
    if (result.match < 0) return {std::string_view::npos, std::string_view::npos};
    return {result.input.size(), result.consumed};
}

extern "C" void cut_drop(cutstream::Plan* plan) { delete plan; }
