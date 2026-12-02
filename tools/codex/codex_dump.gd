extends Node
func _ready():
	await get_tree().process_frame
	var out := {}
	var dir := DirAccess.open("res://data")
	for f in dir.get_files():
		if not f.ends_with(".tres"):
			continue
		var r = load("res://data/" + f)
		if not (r is ChampionData):
			continue
		var c: ChampionData = r
		var abil := []
		for a in c.abilities:
			if a is AbilityData:
				var alt = a.alternate_form()
				var entry := {"key": a.key, "name": a.display_name, "text": AbilityText.effect(a),
					"mana": AbilityText._ranked(a, "mana_cost", "mana_cost_per_rank", 0),
					"cd": AbilityText._ranked(a, "cooldown", "cooldown_per_rank", 0),
					"dtype": a.damage_type_name() if a.deals_damage() else ""}
				if alt != null:
					entry["alt"] = {"name": alt.display_name, "text": AbilityText.effect(alt),
						"mana": AbilityText._ranked(alt, "mana_cost", "mana_cost_per_rank", 0),
						"cd": AbilityText._ranked(alt, "cooldown", "cooldown_per_rank", 0)}
				abil.append(entry)
		var pas := {}
		if c.passive != null:
			pas = {"name": c.passive.display_name, "text": c.passive.description,
				"dmg": AbilityText.passive_damage_line(c.passive), "cd": c.passive.cooldown}
		out[f.get_basename()] = {"abilities": abil, "passive": pas}
	var fa := FileAccess.open("/tmp/codex_kits.json", FileAccess.WRITE)
	fa.store_string(JSON.stringify(out, " "))
	fa.close()
	print("KITS_PATH ", "/tmp/codex_kits.json", " ", out.size())
	get_tree().quit()
