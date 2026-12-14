local result = redis.call("SETNX", KEYS[1], "1")
if result == 1 then
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[1]))
end
return result
