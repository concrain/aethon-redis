local new = {}
for i = 1, #ARGV do
    if redis.call("SISMEMBER", KEYS[1], ARGV[i]) == 0 then
        redis.call("SADD", KEYS[1], ARGV[i])
        new[#new + 1] = ARGV[i]
    end
end
if #new > 0 then
    redis.call("EXPIRE", KEYS[1], 3600)
end
return new
