/*
 * utf8_cjk_fallback_example.h
 *
 * 参考代码片段（面向 khasinski/parasite-eve-pc）：
 * 1. UTF-8 解码器（供 src/main/boot/settings_overlay.h 替换单字节遍历）
 * 2. stb_truetype 主字体 + 外部 CJK 回退字体（相对路径 + Windows 系统字体兜底）
 * 3. 相对路径解析辅助函数（将 portable 模式下的相对光盘/字体路径锚定到可执行文件目录）
 *
 * 注意：本文件为集成参考片段，请根据实际编译单元（settings_overlay.h / pe_ui_raster.c / main.c）
 *       的头文件与内存管理习惯进行适配。
 */

#ifndef PE_ZH_HELPER_SNIPPETS_H
#define PE_ZH_HELPER_SNIPPETS_H

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <SDL3/SDL.h>

/* =========================================================================
 * 1. UTF-8 单码点解码器（兼容非法字节，回退为 U+FFFD）
 * ========================================================================= */
static uint32_t PeZh_Utf8Next(const char **p) {
    const unsigned char *s = (const unsigned char *)*p;
    uint32_t cp;

    if (*s == 0) return 0;
    if (s[0] < 0x80) {
        *p += 1;
        return s[0];
    }
    if ((s[0] & 0xE0) == 0xC0 && (s[1] & 0xC0) == 0x80) {
        cp = ((uint32_t)(s[0] & 0x1F) << 6) | (uint32_t)(s[1] & 0x3F);
        *p += 2;
        return cp >= 0x80 ? cp : 0xFFFD;
    }
    if ((s[0] & 0xF0) == 0xE0 && (s[1] & 0xC0) == 0x80 && (s[2] & 0xC0) == 0x80) {
        cp = ((uint32_t)(s[0] & 0x0F) << 12) |
             ((uint32_t)(s[1] & 0x3F) << 6) |
             (uint32_t)(s[2] & 0x3F);
        *p += 3;
        return cp >= 0x800 ? cp : 0xFFFD;
    }
    if ((s[0] & 0xF8) == 0xF0 && (s[1] & 0xC0) == 0x80 &&
        (s[2] & 0xC0) == 0x80 && (s[3] & 0xC0) == 0x80) {
        cp = ((uint32_t)(s[0] & 0x07) << 18) |
             ((uint32_t)(s[1] & 0x3F) << 12) |
             ((uint32_t)(s[2] & 0x3F) << 6) |
             (uint32_t)(s[3] & 0x3F);
        *p += 4;
        return (cp >= 0x10000 && cp <= 0x10FFFF) ? cp : 0xFFFD;
    }
    *p += 1;
    return 0xFFFD;
}

/* =========================================================================
 * 2. 相对路径解析（基于 SDL_GetBasePath，适配绿色便携包与中文路径）
 * ========================================================================= */
static int PeZh_IsAbsolutePath(const char *path) {
    if (!path || !path[0]) return 0;
    if (path[0] == '/' || path[0] == '\\') return 1;
#ifdef _WIN32
    if (((path[0] >= 'A' && path[0] <= 'Z') || (path[0] >= 'a' && path[0] <= 'z')) &&
        path[1] == ':') {
        return 1;
    }
#endif
    return 0;
}

/*
 * 若 path 为相对路径，拼接到可执行文件所在目录（SDL_GetBasePath()）输出至 out。
 * 若已是绝对路径，原样拷贝。返回 1 表示成功，0 表示缓冲区不足。
 */
static int PeZh_ResolveExeRelativePath(const char *path, char *out, size_t out_size) {
    if (!path || !out || out_size == 0) return 0;
    if (!path[0] || PeZh_IsAbsolutePath(path)) {
        return SDL_strlcpy(out, path, out_size) < out_size;
    }
    const char *base = SDL_GetBasePath(); /* SDL3 返回 UTF-8 且以路径分隔符结尾 */
    if (!base || !base[0]) {
        return SDL_strlcpy(out, path, out_size) < out_size;
    }
    int n = SDL_snprintf(out, out_size, "%s%s", base, path);
    return n >= 0 && (size_t)n < out_size;
}

/* =========================================================================
 * 3. stb_truetype 双字体（主拉丁字体 + 外部 CJK 回退字体）参考框架
 *    前提：调用处已包含 stb_truetype.h 且主字体 s_font 已初始化。
 * ========================================================================= */
#ifdef STB_TRUETYPE_IMPLEMENTATION

typedef struct PeZhCjkFont {
    unsigned char *buffer;
    size_t size;
    stbtt_fontinfo info;
    int ready; /* 0=未初始化, 1=成功, -1=不可用 */
} PeZhCjkFont;

static PeZhCjkFont s_cjkFont = {0};

static int PeZh_LoadFontFileSDL(const char *path, PeZhCjkFont *dst) {
    size_t sz = 0;
    /* SDL_LoadFile 在 Windows 上原生支持 UTF-8 中文路径 */
    void *data = SDL_LoadFile(path, &sz);
    if (!data || sz < 64) {
        if (data) SDL_free(data);
        return 0;
    }
    int offset = stbtt_GetFontOffsetForIndex((const unsigned char *)data, 0);
    if (offset < 0 || (size_t)offset >= sz ||
        !stbtt_InitFont(&dst->info, (const unsigned char *)data, offset)) {
        SDL_free(data);
        return 0;
    }
    dst->buffer = (unsigned char *)data;
    dst->size = sz;
    dst->ready = 1;
    return 1;
}

static int PeZh_EnsureCjkFont(void) {
    if (s_cjkFont.ready != 0) return s_cjkFont.ready > 0;

    /* 优先尝试绿色包内自带的开源中文字体（相对可执行文件目录） */
    static const char *const kBundledCandidates[] = {
        "fonts/ui_cjk.ttf",
        "fonts/ui_cjk.otf",
        "fonts/ui_cjk.ttc",
        NULL
    };
    char resolved[1024];
    for (int i = 0; kBundledCandidates[i]; ++i) {
        if (PeZh_ResolveExeRelativePath(kBundledCandidates[i], resolved, sizeof(resolved)) &&
            PeZh_LoadFontFileSDL(resolved, &s_cjkFont)) {
            return 1;
        }
    }

    /* 兜底尝试系统常见中文字体（避免在未放内置字体时全显示豆腐块） */
#ifdef _WIN32
    static const char *const kSysCandidates[] = {
        "C:\\Windows\\Fonts\\msyh.ttc",
        "C:\\Windows\\Fonts\\simhei.ttf",
        "C:\\Windows\\Fonts\\msyh.ttf",
        NULL
    };
#elif defined(__APPLE__)
    static const char *const kSysCandidates[] = {
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        NULL
    };
#else
    static const char *const kSysCandidates[] = {
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        NULL
    };
#endif
    for (int i = 0; kSysCandidates[i]; ++i) {
        if (PeZh_LoadFontFileSDL(kSysCandidates[i], &s_cjkFont)) {
            return 1;
        }
    }

    s_cjkFont.ready = -1;
    return 0;
}

/*
 * 根据码点选择主字体或 CJK 回退字体，并输出 glyph_index。
 * 在 settings_overlay.h 的 TextWidth / DrawText 中调用即可无缝混合中英文。
 */
static const stbtt_fontinfo *PeZh_PickFontForCodepoint(
    const stbtt_fontinfo *primary, int cp, int *out_glyph) {
    int g = stbtt_FindGlyphIndex(primary, cp);
    if (g != 0) {
        if (out_glyph) *out_glyph = g;
        return primary;
    }
    if (PeZh_EnsureCjkFont()) {
        int cg = stbtt_FindGlyphIndex(&s_cjkFont.info, cp);
        if (cg != 0) {
            if (out_glyph) *out_glyph = cg;
            return &s_cjkFont.info;
        }
    }
    if (out_glyph) *out_glyph = 0;
    return primary;
}

#endif /* STB_TRUETYPE_IMPLEMENTATION */
#endif /* PE_ZH_HELPER_SNIPPETS_H */
