extends RefCounted
# Montador dos equipamentos sobre o humanoide (LOTE-048-C, EXPERIMENTAL). Só apresentação: lê o que o Core diz estar equipado
# (slot -> `visual` do catálogo) e desenha as formas de equipment-looks.json nos pontos de associação do modelo. Nada aqui muda
# item, atributo, alcance, dano ou compatibilidade; trocar este script ou o arquivo de aparência não toca nas regras.
#
# Contrato com o modelo (opcional, ver humanoid.gd): attachment(nome), joints, adopt(chave, cor), release(prefixo) e
# set_equipment(empunhadura, ponta, pivô). Um modelo sem eles recebe as formas com materiais próprios.

var data := {}
var holders: Array[Node3D] = []           # o que este montador pôs no modelo
var report := {}                          # slot -> visual desenhado
static var _issued := 0                   # um prefixo por montagem, único entre montadores que dividem um modelo
var _parts := 0
var _prefix := ""
var _meshes := {}

func _init(looks: Dictionary = {}) -> void:
	data = looks

# O que está equipado: slot -> identificador `visual` do item (ausente quando vazio).
static func worn(entity: Dictionary, goods: Dictionary) -> Dictionary:
	var out := {}
	for item in entity.get("inventory", {}).get("items", []):
		if item["slot"] != null and goods.has(item["item"]):
			out[item["slot"]] = goods[item["item"]].get("visual", item["item"])
	return out

static func kind_of(slot: String) -> String:
	var cut := slot.rfind("-")
	return slot.substr(0, cut) if cut > 0 and slot.substr(cut + 1).is_valid_int() else slot

static func signature(equipped: Dictionary) -> String:
	var keys := equipped.keys()
	keys.sort()
	return "|".join(keys.map(func(k) -> String: return "%s=%s" % [k, equipped[k]]))

# Sem entrada para o `visual`, desenha a forma provisória do slot (alternativa para combinações ainda não modeladas).
func entry_for(visual: Variant, slot: String) -> Dictionary:
	var entries: Dictionary = data.get("equipment", {})
	if visual != null and entries.has(visual):
		return entries[visual]
	return data.get("fallback", {}).get(slot, {})

func clear(model: Variant) -> void:
	for holder in holders:
		if is_instance_valid(holder):
			if holder.get_parent() != null:
				holder.get_parent().remove_child(holder)
			holder.queue_free()
	holders.clear()
	report.clear()
	if model.has_method("release") and _prefix != "":
		model.release(_prefix)
	if model.has_method("set_equipment"):
		model.set_equipment("none", null, null)

# Refaz o que está vestido. Chamado só quando a assinatura muda: equipar, trocar, tirar, reiniciar ou carregar.
func sync(model: Variant, equipped: Dictionary) -> void:
	clear(model)
	_issued += 1
	_prefix = "eq%d:" % _issued
	var grip := "none"
	var tip: Node3D = null
	var pivot: Node3D = null
	var slots: Array = equipped.keys()
	slots.sort_custom(func(a: String, b: String) -> bool:
		var left := 1 if kind_of(a) == "weapon" else 0
		var right := 1 if kind_of(b) == "weapon" else 0
		return left < right or (left == right and a < b))
	for slot in slots:
		var kind := kind_of(slot)   # os lugares do Core têm sufixo quando repetidos (accessory-1, accessory-2)
		var entry := entry_for(equipped[slot], kind)
		if entry.is_empty():
			continue
		if slot.ends_with("-2") and entry.has("point_2"):   # o segundo lugar do mesmo tipo usa o outro ponto
			entry = entry.duplicate()
			entry["point"] = entry["point_2"]
		var made := _build(model, slot, str(equipped[slot]), entry)
		report[slot] = str(equipped[slot])
		if kind == "weapon" and made != null:
			grip = String(entry.get("grip", "none"))
			pivot = made
			tip = made.get_node_or_null("Tip")
	if model.has_method("set_equipment"):
		model.set_equipment(grip, tip, pivot)

func _resolve(model: Variant, point: String) -> Node3D:
	var node: Node3D = model.attachment(point)
	if node == null and "joints" in model:
		node = model.joints.get(point)
	return node

func _build(model: Variant, slot: String, visual: String, entry: Dictionary) -> Node3D:
	var main: Node3D = null
	var made := {}   # ponto -> suporte
	var point := String(entry.get("point", "hand_r"))
	for part in entry.get("parts", []):
		var where := String(part.get("on", point))
		if not made.has(where):
			var parent := _resolve(model, where)
			if parent == null:
				continue
			var holder := Node3D.new()
			holder.name = "Equip_%s_%s" % [slot, visual]
			parent.add_child(holder)
			holders.append(holder)
			made[where] = holder
			if where == point:
				main = holder
				var turn: Array = entry.get("rotation", [0, 0, 0])
				holder.rotation_degrees = Vector3(turn[0], turn[1], turn[2])
				var tip: Array = entry.get("tip", [])
				if tip.size() == 3:
					var marker := Node3D.new()
					marker.name = "Tip"
					marker.position = Vector3(tip[0], tip[1], tip[2])
					holder.add_child(marker)
		_part(model, made[where], part)
	return main

func _part(model: Variant, holder: Node3D, part: Dictionary) -> void:
	var size: Array = part["size"]
	var shape := String(part["shape"])
	var key := "%s%s" % [shape, size]
	if not _meshes.has(key):
		match shape:
			"box":
				var box := BoxMesh.new()
				box.size = Vector3(size[0], size[1], size[2])
				_meshes[key] = box
			"capsule":
				var capsule := CapsuleMesh.new()
				capsule.radius = size[0]
				capsule.height = maxf(size[1], size[0] * 2.0)
				capsule.radial_segments = 8
				capsule.rings = 2
				_meshes[key] = capsule
			"cylinder":
				var cylinder := CylinderMesh.new()
				cylinder.top_radius = size[0]
				cylinder.bottom_radius = size[0]
				cylinder.height = size[1]
				cylinder.radial_segments = 10
				_meshes[key] = cylinder
			_:
				var sphere := SphereMesh.new()
				sphere.radius = size[0]
				sphere.height = size[1]
				sphere.radial_segments = 10
				sphere.rings = 5
				_meshes[key] = sphere
	var c: Array = part.get("color", [0.6, 0.6, 0.6])
	var color := Color(c[0], c[1], c[2])
	var material: StandardMaterial3D
	_parts += 1
	if model.has_method("adopt"):
		material = model.adopt("%s%d" % [_prefix, _parts], color)
	else:
		material = StandardMaterial3D.new()
		material.albedo_color = color
	var node := MeshInstance3D.new()
	node.mesh = _meshes[key]
	node.material_override = material
	var at: Array = part.get("offset", [0, 0, 0])
	node.position = Vector3(at[0], at[1], at[2])
	var turn: Array = part.get("rotation", [0, 0, 0])
	node.rotation_degrees = Vector3(turn[0], turn[1], turn[2])
	holder.add_child(node)
