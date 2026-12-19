local t = world.get_time();
local a = square_x(25, 37).get_ground_tile().find_object(mo_roadsign);
return "ticks=" + t.ticks + " state=" + a.get_state();
