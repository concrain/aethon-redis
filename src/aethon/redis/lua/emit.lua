local lookup_idx = 0
local xadd_idx = 0
for i = 1, #ARGV do
    if ARGV[i] == "__LOOKUP__" then
        lookup_idx = i
    elseif ARGV[i] == "__XADD__" then
        xadd_idx = i
        break
    end
end
if xadd_idx == 0 then
    return redis.error_reply("MISSING_SENTINEL: expected __XADD__ separator in ARGV")
end
local hset_end = (lookup_idx > 0) and (lookup_idx - 1) or (xadd_idx - 1)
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
