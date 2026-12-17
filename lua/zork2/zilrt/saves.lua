-- zilrt/saves.lua: SAVE・RESTORE・ISAVE・IRESTORE と、状態のスナップショット (Lua 5.1 互換のシリアライザ)。
-- refactor-plan.md Phase 5 で ZilRuntime.lua から分けた。入口の ZilRuntime.lua が、すべての
-- モジュールに共通の環境 (表) の中で読み込む。最上位の変数・関数は、その環境に置かれ、
-- ほかのモジュールからそのまま参照できる (元のファイルでは最上位の local だったもの)。

-- ----------------------------------------------------------------------
-- SAVE / RESTORE / ISAVE / IRESTORE (Lua 5.1 互換シリアライザ)
-- ----------------------------------------------------------------------
_obj_index = {}
function _ensure_obj_index()
    for i, o in ipairs(_objects) do _obj_index[o] = i end
end

function _serialize_state()
    _ensure_obj_index()
    local cells_id = {}
    local cells_list = {}
    local function reg_cells(c)
        if not cells_id[c] then
            cells_list[#cells_list + 1] = c
            cells_id[c] = #cells_list
        end
        return cells_id[c]
    end
    local function enc_val(v)
        local tv = type(v)
        if v == nil then return "nil"
        elseif tv == "boolean" then return v and "true" or "false"
        elseif tv == "number" then return tostring(v)
        elseif tv == "string" then return string.format("%q", v)
        elseif tv == "function" then
            local fn = _fn_to_name[v]
            return fn and string.format("H.F(%q)", fn) or "false"
        elseif tv == "table" then
            if v._is_object then
                local oi = _obj_index[v]
                return oi and ("H.O(" .. oi .. ")") or "false"
            elseif v._is_word then
                return string.format("H.W(%q)", v.text)
            elseif v._is_global_ref then
                return string.format("H.G(%q)", v.name)
            elseif v._is_table then
                local cid = reg_cells(v.cells)
                local ow = v.owner and _obj_index[v.owner] or "nil"
                return string.format("H.T(%d,%d,%s)", cid, v.offset or 0, tostring(ow))
            else
                local parts = {}
                for k, item in pairs(v) do
                    local ks = type(k) == "number" and ("[" .. k .. "]") or ("[" .. string.format("%q", tostring(k)) .. "]")
                    parts[#parts + 1] = ks .. "=" .. enc_val(item)
                end
                return "{" .. table.concat(parts, ",") .. "}"
            end
        end
        return "false"
    end

    local out = { "return function(H)\nlocal S={objects={},globals={},cells={}}\n" }
    local obj_chunks = {}
    for i, o in ipairs(_objects) do
        local p_enc = enc_val(o.props)
        local f_parts = {}
        for fl in pairs(o.flags) do f_parts[#f_parts + 1] = string.format("[%q]=true", fl) end
        local p_idx = o.parent and _obj_index[o.parent] or "false"
        local ch_parts = {}
        for _, c in ipairs(o.children) do ch_parts[#ch_parts + 1] = tostring(_obj_index[c]) end
        obj_chunks[#obj_chunks + 1] = string.format(
            "S.objects[%d]={props=%s,flags={%s},parent=%s,children={%s},desc=%q}\n",
            i, p_enc, table.concat(f_parts, ","), tostring(p_idx), table.concat(ch_parts, ","), o.desc or ""
        )
    end
    local g_chunks = {}
    for k, v in pairs(ZG) do
        if type(k) == "string" and k ~= "actions" and k:sub(1, 1) ~= "_" and type(v) ~= "function" then
            if not (type(v) == "table" and (v._is_object or k == "LOW_DIRECTION")) then
                g_chunks[#g_chunks + 1] = string.format("S.globals[%q]=%s\n", k, enc_val(v))
            elseif type(v) == "table" and v._is_object then
                g_chunks[#g_chunks + 1] = string.format("S.globals[%q]=%s\n", k, enc_val(v))
            end
        end
    end
    -- reg_cells が obj_chunks/g_chunks で増えるので最後に cells を書き出す
    local c_idx = 1
    while c_idx <= #cells_list do
        local c = cells_list[c_idx]
        local max_n = 0
        for k in pairs(c) do if type(k) == "number" and k > max_n then max_n = k end end
        local arr = {}
        for j = 1, max_n do arr[j] = enc_val(c[j]) end
        out[#out + 1] = string.format("S.cells[%d]={%s}\n", c_idx, table.concat(arr, ","))
        c_idx = c_idx + 1
    end
    for _, s in ipairs(obj_chunks) do out[#out + 1] = s end
    for _, s in ipairs(g_chunks) do out[#out + 1] = s end
    out[#out + 1] = string.format("S.rng_state=%d\n", _test_rng_state)
    out[#out + 1] = "return S\nend\n"
    return table.concat(out)
end

function _apply_serialized_state(chunk_src)
    local loader, err = load_chunk(chunk_src)
    if not loader then return false end
    local ok, builder = pcall(loader)
    if not ok or type(builder) ~= "function" then return false end
    local cells_pool = {}
    local H = {
        O = function(i) return _objects[i] or false end,
        F = function(name) return Actions:get(name) or false end,
        W = function(text) return _word(text) end,
        G = function(name) return { _is_global_ref = true, name = name } end,
        T = function(cid, off, ow)
            if not cells_pool[cid] then cells_pool[cid] = {} end
            return new_table(cells_pool[cid], off, ow and _objects[ow] or nil)
        end,
    }
    local S = builder(H)
    for cid, arr in pairs(S.cells) do
        if not cells_pool[cid] then cells_pool[cid] = {} end
        for k, v in pairs(arr) do cells_pool[cid][k] = v end
    end
    for i, so in ipairs(S.objects) do
        local o = _objects[i]
        if o then
            o.props = so.props
            o.flags = so.flags
            o.parent = so.parent and _objects[so.parent] or false
            o.children = {}
            for j, ci in ipairs(so.children) do o.children[j] = _objects[ci] end
            o.desc = so.desc
        end
    end
    for k, v in pairs(S.globals) do
        rawset(ZG, k, v)
    end
    if S.rng_state ~= nil then
        _test_rng_seed(S.rng_state)
    end
    return true
end

_mem_saves = {}
function _save_filename(slot)
    if slot and tostring(slot) ~= "" then
        return "zork-" .. tostring(slot):gsub("[^%w_-]", "_") .. ".sav.lua"
    end
    return "zil-save.sav.lua"
end

function ZG.SAVE(slot)
    local f = io.open(_save_filename(slot), "w")
    if not f then return false end
    f:write(_serialize_state())
    f:close()
    return true
end

function ZG.RESTORE(slot)
    local f = io.open(_save_filename(slot), "r")
    if not f then return false end
    local src = f:read("*a")
    f:close()
    return _apply_serialized_state(src)
end

function ZG.ISAVE()
    _mem_saves._auto = _serialize_state()
    return 1
end

function ZG.IRESTORE()
    if not _mem_saves._auto then return 0 end
    return _apply_serialized_state(_mem_saves._auto) and 2 or 0
end

function ZG.LIST_SAVES() return {} end

function ZG.DIROUT(stream, tbl)
    if tbl ~= nil and type(tbl) ~= "boolean" then
        _capture_tbl = tbl
        _capture_chars = {}
    elseif (stream == 0 or stream == -3) and _capture_tbl ~= nil then
        local text = table.concat(_capture_chars)
        local target = _capture_tbl
        _capture_tbl = nil
        _capture_chars = {}
        ZG.PUT(target, 0, #text)
        for pos = 1, #text do
            ZG.PUTB(target, 1 + pos, text:byte(pos))
        end
    end
    return true
end

function ZG._snapshot_state() return _serialize_state() end
function ZG._restore_snapshot(src) return _apply_serialized_state(src) end

function ZG._look_state()
    local here = ZG.HERE
    local lit = ZG._T(ZG.LIT)
    local winner = ZG.WINNER or ZG.PLAYER or ZG.ADVENTURER
    local inv = {}
    if is_object(winner) then
        for _, c in ipairs(winner.children) do
            if not ZG.FSET_p(c, "INVISIBLE") then
                inv[#inv + 1] = { name = c.desc ~= "" and c.desc or c.name }
            end
        end
    end
    local visible = {}
    if lit and is_object(here) then
        for _, c in ipairs(here.children) do
            if c ~= winner and not ZG.FSET_p(c, "INVISIBLE") then
                visible[#visible + 1] = { name = c.desc ~= "" and c.desc or c.name }
            end
        end
    end
    return {
        location = is_object(here) and (here.desc ~= "" and here.desc or here.name) or "",
        lit = lit,
        inventory = inv,
        visible = visible,
    }
end

function ZG.QUIT()
    if _embedded then error({ _zil_quit = true }) end
    os.exit(0)
end
-- ゲームを最初からやり直す。組み込みモード (MCP サーバー) では、組み込んだ側が開始時の
-- 状態へ戻す。通常の起動では、_link が保存した開始時の状態へ戻して GO をやり直す
-- (ZilRuntime.py はプロセスを再起動する。どちらも同じ標準入力から読み続ける)。
_initial_snapshot = nil
_initial_json_baseline = nil
_hot_load_pending = true

function ZG._save_initial_state()
    _initial_json_baseline = ZG.capture_json_baseline()
    if not _embedded then _initial_snapshot = ZG._snapshot_state() end
end

function ZG.RESTART()
    io.flush()
    if _embedded then error({ _zil_restart = true }) end
    if _initial_snapshot == nil then os.exit(0) end
    ZG._restore_snapshot(_initial_snapshot)
    _upper_window = false
    reset_upper_screen()
    local seed = os.getenv("ZILPY_RNG_SEED")
    if seed and seed ~= "" then _test_rng_seed(seed) end  -- 新しいプロセスと同じ乱数の並び
    ZG.GO()
    os.exit(0)
end
function ZG.USL() return true end
function ZG.VERIFY() return true end
function ZG.DIRIN() return true end
-- 出力するウィンドウを選ぶ。上のウィンドウ (1) への出力は上のウィンドウの画面に書き、
-- カーソルは左上に戻る (ZilRuntime.py の screen.py と同じ)
function ZG.SCREEN(window)
    _upper_window = (tonumber(window) == 1)
    if _upper_window then _upper_row, _upper_col = 1, 1 end
    return true
end
-- ウィンドウを消す。-1・-2・1 で上のウィンドウの画面を消す。打ち込み済みのキーは捨てる
function ZG.CLEAR(window)
    window = tonumber(window) or -1
    _pending_keys = {}
    if window == -1 or window == -2 or window == 1 then
        _upper_screen = {}
        _upper_row, _upper_col = 1, 1
    end
    return true
end
function ZG.SPLIT() return true end
-- 上のウィンドウのカーソルを動かす (行・桁は 1 始まり。負の行は無視する)
function ZG.CURSET(row, col)
    row, col = tonumber(row), tonumber(col) or 1
    if row ~= nil and row > 0 then
        _upper_row, _upper_col = row, math.max(col, 1)
    end
    return true
end
function ZG.HLIGHT() return true end
function ZG.BUFOUT() return true end
-- 上のウィンドウで、カーソルから行の終わりまでを消す
function ZG.ERASE(value)
    if _upper_window and (tonumber(value) or 1) == 1 then
        local line = _upper_screen[_upper_row]
        if line ~= nil then
            for c = #line, _upper_col, -1 do line[c] = nil end
            _upper_dirty = true
        end
    end
    return true
end
function ZG.BLOAT() return true end
function ZG.GC() return true end

-- ----------------------------------------------------------------------
-- JSON セーブ・ロード / ホットリスタート (ゲーム書き換え後の再プレイ対応)
-- ----------------------------------------------------------------------
ZG.JSON_SAVE_SUFFIX = ".sav.json"
ZG.JSON_SAVE_FORMAT = "zilpy-json-v1"

local _JSON_NULL = {}
local _JSON_EMPTY_ARR_MT = { _json_array = true }

local function _json_array(t)
    return setmetatable(t or {}, _JSON_EMPTY_ARR_MT)
end

local function _json_escape_str(s)
    local map = {
        ["\\"] = "\\\\", ['"'] = '\\"', ["\b"] = "\\b",
        ["\f"] = "\\f", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t",
    }
    return '"' .. s:gsub('[%z\1-\31\\"]', function(c)
        return map[c] or string.format("\\u%04x", c:byte())
    end) .. '"'
end

local function _json_is_array(t)
    local mt = getmetatable(t)
    if mt == _JSON_EMPTY_ARR_MT then
        local max_n = 0
        for k in pairs(t) do
            if type(k) == "number" and k > max_n then max_n = k end
        end
        return true, max_n
    end
    local n = 0
    local count = 0
    for k in pairs(t) do
        if type(k) ~= "number" or k < 1 or math.floor(k) ~= k then return false, 0 end
        if k > n then n = k end
        count = count + 1
    end
    if count == 0 then return false, 0 end
    return true, n
end

local function _json_encode(v)
    if v == nil or v == _JSON_NULL then return "null" end
    local tv = type(v)
    if tv == "boolean" then return v and "true" or "false" end
    if tv == "number" then
        if v ~= v or v == math.huge or v == -math.huge then return "null" end
        return tostring(v)
    end
    if tv == "string" then return _json_escape_str(v) end
    if tv == "table" then
        local is_arr, n = _json_is_array(v)
        if is_arr then
            local parts = {}
            for i = 1, n do
                parts[i] = _json_encode(v[i])
            end
            return "[" .. table.concat(parts, ",") .. "]"
        else
            local keys = {}
            for k in pairs(v) do keys[#keys + 1] = tostring(k) end
            table.sort(keys)
            local parts = {}
            for _, ks in ipairs(keys) do
                local val = v[ks]
                if val == nil then val = v[tonumber(ks)] end
                parts[#parts + 1] = _json_escape_str(ks) .. ":" .. _json_encode(val)
            end
            return "{" .. table.concat(parts, ",") .. "}"
        end
    end
    return "null"
end

local function _json_decode(str)
    if type(str) ~= "string" then return nil end
    local pos = 1
    local len = #str
    local function skip_ws()
        while pos <= len and str:sub(pos, pos):match("%s") do pos = pos + 1 end
    end
    local parse_val
    local function parse_str()
        pos = pos + 1
        local out = {}
        while pos <= len do
            local ch = str:sub(pos, pos)
            if ch == '"' then pos = pos + 1; return table.concat(out) end
            if ch == "\\" then
                local nx = str:sub(pos + 1, pos + 1)
                local esc = { ['"'] = '"', ["\\"] = "\\", ["/"] = "/", b = "\b", f = "\f", n = "\n", r = "\r", t = "\t" }
                if esc[nx] then
                    out[#out + 1] = esc[nx]
                    pos = pos + 2
                elseif nx == "u" then
                    local hex = str:sub(pos + 2, pos + 5)
                    local code = tonumber(hex, 16) or 32
                    if code < 128 then
                        out[#out + 1] = string.char(code)
                    elseif code < 2048 then
                        out[#out + 1] = string.char(192 + math.floor(code / 64), 128 + (code % 64))
                    else
                        out[#out + 1] = string.char(
                            224 + math.floor(code / 4096),
                            128 + (math.floor(code / 64) % 64),
                            128 + (code % 64)
                        )
                    end
                    pos = pos + 6
                else
                    out[#out + 1] = nx
                    pos = pos + 2
                end
            else
                out[#out + 1] = ch
                pos = pos + 1
            end
        end
        error("unterminated string")
    end
    local function parse_arr()
        pos = pos + 1
        local arr = _json_array({})
        local idx = 1
        skip_ws()
        if str:sub(pos, pos) == "]" then pos = pos + 1; return arr end
        while pos <= len do
            local val = parse_val()
            arr[idx] = val
            idx = idx + 1
            skip_ws()
            local ch = str:sub(pos, pos)
            if ch == "]" then pos = pos + 1; return arr end
            if ch ~= "," then error("expected ',' or ']'") end
            pos = pos + 1
        end
        error("unterminated array")
    end
    local function parse_obj()
        pos = pos + 1
        local obj = {}
        skip_ws()
        if str:sub(pos, pos) == "}" then pos = pos + 1; return obj end
        while pos <= len do
            skip_ws()
            if str:sub(pos, pos) ~= '"' then error("expected string key") end
            local k = parse_str()
            skip_ws()
            if str:sub(pos, pos) ~= ":" then error("expected ':'") end
            pos = pos + 1
            obj[k] = parse_val()
            skip_ws()
            local ch = str:sub(pos, pos)
            if ch == "}" then pos = pos + 1; return obj end
            if ch ~= "," then error("expected ',' or '}'") end
            pos = pos + 1
        end
        error("unterminated object")
    end
    parse_val = function()
        skip_ws()
        local ch = str:sub(pos, pos)
        if ch == '"' then return parse_str()
        elseif ch == "{" then return parse_obj()
        elseif ch == "[" then return parse_arr()
        elseif str:sub(pos, pos + 3) == "true" then pos = pos + 4; return true
        elseif str:sub(pos, pos + 4) == "false" then pos = pos + 5; return false
        elseif str:sub(pos, pos + 3) == "null" then pos = pos + 4; return _JSON_NULL
        else
            local num = str:match("^-?%d+%.?%d*[eE]?[+-]?%d*", pos)
            if num and #num > 0 then
                pos = pos + #num
                return tonumber(num)
            end
            error("unexpected token at " .. pos)
        end
    end
    local ok, res = pcall(parse_val)
    if not ok then return nil end
    return res
end

local function _json_canonical(v, seen)
    if v == nil then return "N" end
    local tv = type(v)
    if tv == "boolean" then return v and "B:1" or "B:0" end
    if tv == "number" then return "I:" .. tostring(v) end
    if tv == "string" then return "S:" .. string.format("%q", v) end
    if tv == "function" then
        local fn = _fn_to_name[v]
        return fn and ("F:" .. fn) or "F:?"
    end
    if tv == "table" then
        if v._is_object then return "O:" .. tostring(v.name) end
        if v._is_word then return "W:" .. tostring(v.text) end
        if v._is_global_ref then return "G:" .. tostring(v.name) end
        if v._is_table then
            seen = seen or {}
            local ow = v.owner and tostring(v.owner.name) or ""
            if seen[v.cells] then return "TC:" .. tostring(v.offset or 0) .. ":" .. ow end
            seen[v.cells] = true
            local max_n = 0
            for k in pairs(v.cells) do if type(k) == "number" and k > max_n then max_n = k end end
            local parts = {}
            for i = 1, max_n do parts[i] = _json_canonical(v.cells[i], seen) end
            seen[v.cells] = nil
            return "T:" .. tostring(v.offset or 0) .. ":" .. ow .. ":[" .. table.concat(parts, ",") .. "]"
        end
        seen = seen or {}
        if seen[v] then return "LC" end
        seen[v] = true
        local keys = {}
        for k in pairs(v) do keys[#keys + 1] = k end
        table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
        local parts = {}
        for _, k in ipairs(keys) do
            parts[#parts + 1] = _json_canonical(k, seen) .. "=" .. _json_canonical(v[k], seen)
        end
        seen[v] = nil
        return "{" .. table.concat(parts, ",") .. "}"
    end
    return "U:" .. tv
end

function ZG.capture_json_baseline()
    local objects_base = {}
    for _, o in ipairs(_objects) do
        local ch = {}
        for i, c in ipairs(o.children) do ch[i] = c.name end
        local fl = {}
        for f in pairs(o.flags) do fl[f] = true end
        local props = {}
        for k, v in pairs(o.props) do props[k] = _json_canonical(v) end
        objects_base[o.name] = {
            parent = o.parent and o.parent.name or false,
            children = table.concat(ch, "\0"),
            flags = fl,
            props = props,
            desc = o.desc or "",
        }
    end
    local globals_base = {}
    for k, v in pairs(ZG) do
        if type(k) == "string" and k ~= "actions" and k:sub(1, 1) ~= "_" and type(v) ~= "function" then
            if not (type(v) == "table" and k == "LOW_DIRECTION") then
                globals_base[k] = _json_canonical(v)
            end
        end
    end
    return { objects = objects_base, globals = globals_base }
end

function ZG.collect_json_state()
    local baseline = _initial_json_baseline
    local cells_id = {}
    local cells_list = {}
    local function reg_cells(c)
        if not cells_id[c] then
            cells_list[#cells_list + 1] = c
            cells_id[c] = #cells_list
        end
        return cells_id[c]
    end
    local function enc_val(v)
        if v == nil then return _JSON_NULL end
        local tv = type(v)
        if tv == "boolean" or tv == "number" or tv == "string" then return v end
        if tv == "function" then
            local fn = _fn_to_name[v]
            return fn and { ["$t"] = "fn", name = fn } or false
        end
        if tv == "table" then
            if v._is_object then return { ["$t"] = "obj", name = v.name } end
            if v._is_word then return { ["$t"] = "word", text = v.text } end
            if v._is_global_ref then return { ["$t"] = "gref", name = v.name } end
            if v._is_table then
                local cid = reg_cells(v.cells)
                return {
                    ["$t"] = "table",
                    cid = cid,
                    offset = v.offset or 0,
                    owner = v.owner and v.owner.name or _JSON_NULL,
                }
            end
            local has_non_str = false
            for k in pairs(v) do
                if type(k) ~= "string" then has_non_str = true; break end
            end
            if has_non_str then
                local items = _json_array({})
                for k, item in pairs(v) do
                    items[#items + 1] = _json_array({ enc_val(k), enc_val(item) })
                end
                return { ["$t"] = "dict", items = items }
            end
            local map = {}
            for k, item in pairs(v) do map[k] = enc_val(item) end
            if map["$t"] ~= nil then return { ["$t"] = "raw_dict", data = map } end
            return map
        end
        return false
    end

    local globals_out = {}
    local base_globals = baseline and baseline.globals or nil
    for k, v in pairs(ZG) do
        if type(k) == "string" and k ~= "actions" and k:sub(1, 1) ~= "_" and type(v) ~= "function" then
            if not (type(v) == "table" and k == "LOW_DIRECTION") then
                if not (base_globals and base_globals[k] ~= nil and _json_canonical(v) == base_globals[k]) then
                    globals_out[k] = enc_val(v)
                end
            end
        end
    end

    local objects_out = {}
    local base_objects = baseline and baseline.objects or nil
    for _, o in ipairs(_objects) do
        local cur_parent = o.parent and o.parent.name or false
        local cur_ch_names = {}
        for i, c in ipairs(o.children) do cur_ch_names[i] = c.name end
        local cur_ch_key = table.concat(cur_ch_names, "\0")
        local base_o = base_objects and base_objects[o.name] or nil
        local entry = {}
        local changed = false
        if not base_o then
            entry.parent = cur_parent or _JSON_NULL
            entry.children = _json_array(cur_ch_names)
            local fl = _json_array({})
            for f in pairs(o.flags) do fl[#fl + 1] = f end
            table.sort(fl)
            if #fl > 0 then entry.flags_add = fl end
            local pr = {}
            local has_pr = false
            for k, v in pairs(o.props) do pr[k] = enc_val(v); has_pr = true end
            if has_pr then entry.props = pr end
            if (o.desc or "") ~= "" then entry.desc = o.desc end
            changed = true
        else
            if cur_parent ~= base_o.parent then
                entry.parent = cur_parent or _JSON_NULL
                changed = true
            end
            if cur_ch_key ~= base_o.children then
                entry.children = _json_array(cur_ch_names)
                changed = true
            end
            local fl_add, fl_del = _json_array({}), _json_array({})
            for f in pairs(o.flags) do
                if not base_o.flags[f] then fl_add[#fl_add + 1] = f end
            end
            for f in pairs(base_o.flags) do
                if not o.flags[f] then fl_del[#fl_del + 1] = f end
            end
            table.sort(fl_add)
            table.sort(fl_del)
            if #fl_add > 0 then entry.flags_add = fl_add; changed = true end
            if #fl_del > 0 then entry.flags_del = fl_del; changed = true end
            local pr_chg = {}
            local has_pr = false
            for k, v in pairs(o.props) do
                if base_o.props[k] == nil or _json_canonical(v) ~= base_o.props[k] then
                    pr_chg[k] = enc_val(v)
                    has_pr = true
                end
            end
            if has_pr then entry.props = pr_chg; changed = true end
            local pr_del = _json_array({})
            for k in pairs(base_o.props) do
                if o.props[k] == nil then pr_del[#pr_del + 1] = k end
            end
            table.sort(pr_del)
            if #pr_del > 0 then entry.props_del = pr_del; changed = true end
            if (o.desc or "") ~= base_o.desc then
                entry.desc = o.desc or ""
                changed = true
            end
        end
        if changed then objects_out[o.name] = entry end
    end

    local cells_out = {}
    local c_idx = 1
    while c_idx <= #cells_list do
        local c = cells_list[c_idx]
        local max_n = 0
        for k in pairs(c) do if type(k) == "number" and k > max_n then max_n = k end end
        local arr = _json_array({})
        for j = 1, max_n do arr[j] = enc_val(c[j]) end
        cells_out[tostring(c_idx)] = arr
        c_idx = c_idx + 1
    end

    return {
        format = ZG.JSON_SAVE_FORMAT,
        mode = baseline and "diff" or "full",
        runtime = "lua",
        object_count = #_objects,
        globals = globals_out,
        objects = objects_out,
        cells = cells_out,
        random = { kind = "test_rng", state = _test_rng_state },
    }
end

function ZG.apply_json_state(data)
    if type(data) ~= "table" or data.format ~= ZG.JSON_SAVE_FORMAT then return false end
    local obj_by_name = {}
    for _, o in ipairs(_objects) do obj_by_name[o.name] = o end
    local cells_pool = {}
    local warnings = {}

    local function dec_val(v)
        if v == nil or v == _JSON_NULL then return nil end
        if type(v) ~= "table" then return v end
        local tag = v["$t"]
        if tag ~= nil then
            if tag == "obj" then
                local o = obj_by_name[v.name]
                if not o then warnings[#warnings + 1] = "missing object " .. tostring(v.name); return false end
                return o
            elseif tag == "fn" then
                local fn = Actions:get(v.name)
                if not fn then warnings[#warnings + 1] = "missing routine " .. tostring(v.name); return false end
                return fn
            elseif tag == "word" then
                return _word(tostring(v.text or ""))
            elseif tag == "gref" then
                return { _is_global_ref = true, name = tostring(v.name or "") }
            elseif tag == "table" then
                local cid = tonumber(v.cid) or 0
                if not cells_pool[cid] then cells_pool[cid] = {} end
                local ow = (v.owner ~= nil and v.owner ~= _JSON_NULL) and obj_by_name[v.owner] or nil
                return new_table(cells_pool[cid], tonumber(v.offset) or 0, ow)
            elseif tag == "dict" then
                local res = {}
                if type(v.items) == "table" then
                    for _, pair in ipairs(v.items) do
                        if type(pair) == "table" then
                            local dk = dec_val(pair[1])
                            if dk ~= nil then res[dk] = dec_val(pair[2]) end
                        end
                    end
                end
                return res
            elseif tag == "raw_dict" then
                local res = {}
                if type(v.data) == "table" then
                    for k, item in pairs(v.data) do res[k] = dec_val(item) end
                end
                return res
            end
        end
        local res = {}
        for k, item in pairs(v) do res[k] = dec_val(item) end
        return res
    end

    if type(data.cells) == "table" then
        for cid_str, arr in pairs(data.cells) do
            local cid = tonumber(cid_str)
            if cid and type(arr) == "table" then
                if not cells_pool[cid] then cells_pool[cid] = {} end
                local target = cells_pool[cid]
                for k in pairs(target) do target[k] = nil end
                local max_n = 0
                for k in pairs(arr) do if type(k) == "number" and k > max_n then max_n = k end end
                for i = 1, max_n do target[i] = dec_val(arr[i]) end
            end
        end
    end

    local desired_children = {}
    if type(data.objects) == "table" then
        for obj_name, entry in pairs(data.objects) do
            local o = obj_by_name[obj_name]
            if not o then
                warnings[#warnings + 1] = "skip removed object " .. tostring(obj_name)
            elseif type(entry) == "table" then
                if type(entry.flags_add) == "table" then
                    for _, f in ipairs(entry.flags_add) do o.flags[tostring(f)] = true end
                end
                if type(entry.flags_del) == "table" then
                    for _, f in ipairs(entry.flags_del) do o.flags[tostring(f)] = nil end
                end
                if type(entry.props) == "table" then
                    for k, v in pairs(entry.props) do o.props[k] = dec_val(v) end
                end
                if type(entry.props_del) == "table" then
                    for _, k in ipairs(entry.props_del) do o.props[k] = nil end
                end
                if entry.desc ~= nil and entry.desc ~= _JSON_NULL then
                    o.desc = tostring(entry.desc)
                end
                if entry.parent ~= nil then
                    if entry.parent == _JSON_NULL or entry.parent == false then
                        o.parent = false
                    else
                        local po = obj_by_name[entry.parent]
                        if po then
                            o.parent = po
                        else
                            warnings[#warnings + 1] = "parent " .. tostring(entry.parent) .. " missing"
                            o.parent = false
                        end
                    end
                end
                if type(entry.children) == "table" then
                    desired_children[o] = entry.children
                end
            end
        end
    end

    -- 全オブジェクト間で parent <-> children の双方向整合性を修復 (新規オブジェクトの初期配置も保持)
    local actual_children = {}
    for _, o in ipairs(_objects) do actual_children[o] = {} end
    for _, o in ipairs(_objects) do
        if o.parent and actual_children[o.parent] then
            local list = actual_children[o.parent]
            list[#list + 1] = o
        elseif o.parent then
            o.parent = false
        end
    end
    for _, o in ipairs(_objects) do
        local members = actual_children[o]
        local member_set = {}
        for _, m in ipairs(members) do member_set[m] = true end
        local ordered = {}
        local seen = {}
        if desired_children[o] then
            for _, cname in ipairs(desired_children[o]) do
                local ch = obj_by_name[cname]
                if ch and member_set[ch] and not seen[ch] then
                    ordered[#ordered + 1] = ch
                    seen[ch] = true
                end
            end
        else
            for _, ch in ipairs(o.children) do
                if member_set[ch] and not seen[ch] then
                    ordered[#ordered + 1] = ch
                    seen[ch] = true
                end
            end
        end
        for _, m in ipairs(members) do
            if not seen[m] then
                ordered[#ordered + 1] = m
                seen[m] = true
            end
        end
        o.children = ordered
    end

    if type(data.globals) == "table" then
        for k, v in pairs(data.globals) do
            if type(k) == "string" and k ~= "actions" and k:sub(1, 1) ~= "_" then
                local existing = rawget(ZG, k)
                if existing ~= nil and type(existing) ~= "function" then
                    rawset(ZG, k, dec_val(v))
                else
                    warnings[#warnings + 1] = "skip unknown global " .. k
                end
            end
        end
    end

    if type(data.random) == "table" and data.random.kind == "test_rng" and type(data.random.state) == "number" then
        _test_rng_seed(data.random.state)
    end

    if #warnings > 0 then
        io.stderr:write("[ZilRuntime] JSON restore warnings: " .. table.concat(warnings, ", ") .. "\n")
    end
    return true
end

function _json_save_filename(slot)
    if slot and tostring(slot) ~= "" then
        local s = tostring(slot)
        if s:find("[/\\]") or s:lower():sub(-5) == ".json" then
            return s
        end
        return "zil-save." .. s:gsub("[^%w_-]", "_") .. ZG.JSON_SAVE_SUFFIX
    end
    return "zil-save" .. ZG.JSON_SAVE_SUFFIX
end

function ZG.SAVE_JSON(slot)
    local path = _json_save_filename(slot)
    local f = io.open(path, "w")
    if not f then return false end
    f:write(_json_encode(ZG.collect_json_state()))
    f:close()
    return true
end

function ZG.RESTORE_JSON(slot)
    local path = _json_save_filename(slot)
    local f = io.open(path, "r")
    if not f then return false end
    local src = f:read("*a")
    f:close()
    local data = _json_decode(src)
    if not data then return false end
    return ZG.apply_json_state(data)
end

function ZG.LIST_JSON_SAVES() return {} end

function ZG.HOT_RESTART(slot)
    local target = (slot and tostring(slot) ~= "") and tostring(slot) or "hotrestart"
    if not ZG.SAVE_JSON(target) then return false end
    if _embedded then return false end
    local path = _json_save_filename(target)
    local lua_bin = (type(arg) == "table" and arg[-1]) or "lua"
    local script = (type(arg) == "table" and arg[0]) or nil
    if not script then
        io.stderr:write("[ZilRuntime] Saved JSON to " .. path .. ". Restart with --load-json " .. path .. "\n")
        return false
    end
    io.flush()
    local cmd_parts = { '"' .. lua_bin .. '"', '"' .. script .. '"', "--load-json", '"' .. path .. '"' }
    os.execute(table.concat(cmd_parts, " "))
    os.exit(0)
end

function _extract_cli_hot_load()
    if type(arg) ~= "table" then return nil end
    for i = 1, #arg do
        local a = arg[i]
        if a == "--load-json" then
            local nxt = arg[i + 1]
            if nxt and nxt:sub(1, 1) ~= "-" then return nxt end
            return ""
        elseif type(a) == "string" and a:sub(1, 12) == "--load-json=" then
            return a:sub(13)
        end
    end
    return nil
end

function _consume_hot_load()
    if not _hot_load_pending then return false end
    _hot_load_pending = false
    local target = os.getenv("ZILPY_HOT_LOAD")
    if target == nil then target = _extract_cli_hot_load() end
    if target == nil then return false end
    local slot = target:match("^%s*(.-)%s*$")
    if slot == "" then slot = nil end
    if ZG.RESTORE_JSON(slot) then
        io.write("[ZilRuntime] Hot-restarted from JSON save (" .. (slot or "default") .. ").\n")
        return true
    end
    io.write("[ZilRuntime] Failed to hot-load JSON save (" .. (slot or "default") .. ").\n")
    return false
end
