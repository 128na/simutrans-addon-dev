local t = world.get_time();
local a = square_x(22, 27).get_ground_tile().find_object(mo_roadsign);
local c = square_x(26, 37).get_ground_tile().find_object(mo_roadsign);
return "ticks=" + t.ticks + " A=" + a.get_state() + " C=" + c.get_state();
