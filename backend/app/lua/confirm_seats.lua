-- Confirm seats as sold (after payment)
-- KEYS[1] = seat:status:{event_id} (hash)
-- ARGV[1] = expected_order_id
-- ARGV[2] = seat_count
-- ARGV[3..3+N-1] = seat_ids
-- ARGV[3+N..3+2N-1] = lock keys

local expected_order = ARGV[1]
local seat_count = tonumber(ARGV[2])
local confirmed = 0

for i = 1, seat_count do
    local seat_id = ARGV[2 + i]
    local lock_key = ARGV[2 + seat_count + i]

    local current_lock = redis.call('GET', lock_key)
    if current_lock == expected_order then
        redis.call('HSET', KEYS[1], seat_id, 'sold')
        redis.call('DEL', lock_key)
        confirmed = confirmed + 1
    end
end

return cjson.encode({ok=true, confirmed=confirmed})
