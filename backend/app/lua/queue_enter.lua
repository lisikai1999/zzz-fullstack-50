-- Atomic queue entry
-- KEYS[1] = queue:counter:{event_id}
-- KEYS[2] = queue:position:{event_id}:{user_id}
-- KEYS[3] = queue:{event_id} (list)
-- ARGV[1] = user_id

local existing = redis.call('GET', KEYS[2])
if existing then
    return cjson.encode({ok=false, error='already_in_queue', position=tonumber(existing)})
end

local position = redis.call('INCR', KEYS[1])
redis.call('SET', KEYS[2], tostring(position), 'EX', 3600)
redis.call('RPUSH', KEYS[3], ARGV[1])

return cjson.encode({ok=true, position=position})
