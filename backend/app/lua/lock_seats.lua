-- Batch atomic seat locking (with consistency verification)
-- KEYS[1] = seat:status:{event_id} (hash — source of truth)
-- KEYS[2] = inventory:{event_id} (counter — derived, may drift)
-- ARGV[1] = order_id
-- ARGV[2] = lock_ttl_seconds
-- ARGV[3] = seat_count
-- ARGV[4..4+N-1] = seat_ids
-- ARGV[4+N..4+2N-1] = lock keys (seat:lock:{event_id}:{seat_id})

local order_id = ARGV[1]
local lock_ttl = tonumber(ARGV[2])
local seat_count = tonumber(ARGV[3])

-- Phase 1: verify all seats available AND lock keys are free
for i = 1, seat_count do
    local seat_id = ARGV[3 + i]
    local lock_key = ARGV[3 + seat_count + i]
    local status = redis.call('HGET', KEYS[1], seat_id)
    if status ~= 'available' then
        return cjson.encode({ok=false, error='seat_unavailable', seat_id=seat_id, current=status or 'nil'})
    end
    -- Double-check: if seat says available but a lock key exists, it's inconsistent
    local existing_lock = redis.call('GET', lock_key)
    if existing_lock then
        -- Fix: mark seat as locked to match reality
        redis.call('HSET', KEYS[1], seat_id, 'locked')
        return cjson.encode({ok=false, error='seat_unavailable', seat_id=seat_id, current='locked(repaired)'})
    end
end

-- Phase 2: check inventory (use counter as fast path, but trust hash as truth)
local remaining = tonumber(redis.call('GET', KEYS[2]) or '0')
if remaining < seat_count then
    return cjson.encode({ok=false, error='insufficient_inventory', remaining=remaining})
end

-- Phase 3: lock all seats atomically
for i = 1, seat_count do
    local seat_id = ARGV[3 + i]
    local lock_key = ARGV[3 + seat_count + i]
    redis.call('HSET', KEYS[1], seat_id, 'locked')
    redis.call('SET', lock_key, order_id, 'EX', lock_ttl)
end

-- Phase 4: decrement inventory
redis.call('DECRBY', KEYS[2], seat_count)

return cjson.encode({ok=true, locked=seat_count})
