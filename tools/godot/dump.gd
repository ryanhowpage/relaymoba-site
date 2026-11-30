extends Node
func _ready():
	await get_tree().process_frame
	var out := []
	var dir := DirAccess.open("res://data")
	for f in dir.get_files():
		if not f.ends_with(".tres"):
			continue
		var r = load("res://data/" + f)
		if r == null or not (r is ChampionData):
			continue
		var c := {"key": f.get_basename(), "name": r.display_name, "class": r.champion_class, "title": r.get("title"), "faction": r.get("faction"), "lore": r.get("lore"), "description": r.description}
		var stats := {}
		for s in ["max_hp","hp_per_level","hp_regen","max_mana","mana_per_level","mana_regen","mana_regen_per_level","attack_damage","ad_per_level","attack_speed","attack_range","windup_fraction","projectile_speed","armor","armor_per_level","energy_resist","energy_resist_per_level","move_speed"]:
			stats[s] = r.get(s)
		c["stats"] = stats
		c["skill_priority"] = Array(r.skill_priority) if r.get("skill_priority") != null else []
		var abs := []
		for a in r.abilities:
			var e := {"key": a.key, "name": a.display_name, "kind": a.kind, "effect": AbilityText.effect(a), "mana": AbilityText._ranked(a, "mana_cost", "mana_cost_per_rank", 0), "cooldown": AbilityText._ranked(a, "cooldown", "cooldown_per_rank", 0), "range": a.cast_range, "radius": a.radius, "width": a.width}
			var nv = a.get("night_variant")
			if nv != null:
				e["night"] = AbilityText.effect(nv)
			abs.append(e)
		c["abilities"] = abs
		var p = r.passive
		c["passive"] = {"name": p.display_name, "description": p.description} if p != null else {}
		var tl := []
		for t in r.talents:
			var opts := []
			for o in t.options:
				opts.append({"name": o.display_name, "description": o.description})
			tl.append({"level": t.level, "options": opts})
		c["talents"] = tl
		out.append(c)
	var fa := FileAccess.open("/tmp/kits.json", FileAccess.WRITE)
	fa.store_string(JSON.stringify(out, "  "))
	print("dumped ", out.size())
	get_tree().quit()
