local lookup_idx = 0
local index_idx = 0
local expect_idx = 0
local xadd_idx = 0
for i = 1, #ARGV do
    if ARGV[i] == "__LOOKUP__" then
        lookup_idx = i
    elseif ARGV[i] == "__INDEX__" then
        index_idx = i
    elseif ARGV[i] == "__EXPECT__" then
        expect_idx = i
    elseif ARGV[i] == "__XADD__" then
        xadd_idx = i
        break
    end
end
if xadd_idx == 0 then
    return redis.error_reply("MISSING_SENTINEL: expected __XADD__ separator in ARGV")
end
local hset_end = xadd_idx - 1
if lookup_idx > 0 and lookup_idx - 1 < hset_end then hset_end = lookup_idx - 1 end
if index_idx > 0 and index_idx - 1 < hset_end then hset_end = index_idx - 1 end
if expect_idx > 0 and expect_idx - 1 < hset_end then hset_end = expect_idx - 1 end
if expect_idx > 0 then
    local current = redis.call("HGET", KEYS[1], "status") or ""
    if current ~= ARGV[expect_idx + 1] then
        return redis.error_reply("STALE_STATUS: status is " .. current .. ", the door read " .. ARGV[expect_idx + 1])
    end
end
if hset_end > 0 and hset_end % 2 ~= 0 then
    return redis.error_reply("SENTINEL_COLLISION: HSET region has odd entry count (" .. hset_end .. ")")
end
if hset_end > 0 then
    redis.call("HSET", KEYS[1], unpack(ARGV, 1, hset_end))
end
local xadd_args = {}
for i = xadd_idx + 1, #ARGV do
    xadd_args[#xadd_args + 1] = ARGV[i]
end
if index_idx > 0 then
    local i = index_idx + 1
    while i < xadd_idx and ARGV[i] ~= "__LOOKUP__" do
        redis.call("SADD", ARGV[i], ARGV[i + 1])
        i = i + 2
    end
end
if lookup_idx > 0 then
    for i = lookup_idx + 1, xadd_idx - 1 do
        local value = redis.call("HGET", KEYS[1], ARGV[i])
        if not value then
            return redis.error_reply("LOOKUP_EMPTY: field " .. ARGV[i] .. " not set in hash " .. KEYS[1])
        end
        xadd_args[#xadd_args + 1] = ARGV[i]
        xadd_args[#xadd_args + 1] = value
    end
end
if #xadd_args == 0 then
    return redis.error_reply("EMPTY_XADD: no event fields after __XADD__ sentinel")
end
return redis.call("XADD", KEYS[2], "MAXLEN", "~", "10000", "*", unpack(xadd_args))
