-- Release seats back to available (strict ownership)
-- KEYS[1] = seat:status:{event_id} (hash)
-- KEYS[2] = inventory:{event_id} (counter)
-- ARGV[1] = expected_order_id (must match lock holder; pass "__SYSTEM_EXPIRE__" for timeout-driven release)
-- ARGV[2] = seat_count
-- ARGV[3..3+N-1] = seat_ids
-- ARGV[3+N..3+2N-1] = lock keys

local expected_order = ARGV[1]
local seat_count = tonumber(ARGV[2])
local released = 0
local skipped = 0

for i = 1, seat_count do
    local seat_id = ARGV[2 + i]
    local lock_key = ARGV[2 + seat_count + i]

    local current_lock = redis.call('GET', lock_key)
    local status = redis.call('HGET', KEYS[1], seat_id)

    if current_lock == expected_order then
        -- Owner-initiated release: verified holder
        if status == 'locked' then
            redis.call('HSET', KEYS[1], seat_id, 'available')
            redis.call('DEL', lock_key)
            redis.call('INCR', KEYS[2])
            released = released + 1
        end
    elseif expected_order == '__SYSTEM_EXPIRE__' and current_lock == false then
        -- System expiry: lock TTL already gone, clean up stale locked status
        if status == 'locked' then
            redis.call('HSET', KEYS[1], seat_id, 'available')
            redis.call('INCR', KEYS[2])
            released = released + 1
        end
    else
        -- Mismatch: this order does NOT hold the lock — refuse to release
        skipped = skipped + 1
    end
end

return cjson.encode({ok=true, released=released, skipped=skipped})
