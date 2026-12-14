local current = redis.call("HGET", KEYS[1], ARGV[1])
if current == false then
    return "FIELD_ABSENT"
end
if current == ARGV[2] then
    redis.call("HSET", KEYS[1], ARGV[1], ARGV[3])
    return "OK"
end
return "CAS_MISMATCH:" .. current
