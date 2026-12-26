extends RefCounted
## Local DVR library. Save creates a fresh slot. Listing and opening never
## create or repair files. An interrupted but complete stage stays playable.

const Recording := preload("res://practice/Recording.gd")
const FOLDER := "recordings-v1"
const COMMITTED := "flight.kvr"
const STAGED := "pending.kvr"
const MAX_SLOTS := 24
const MAX_BYTES := 128 * 1024 * 1024
var error := ""


static func _valid_slot(slot) -> bool:
	return typeof(slot) == TYPE_INT and slot >= 1 and slot <= MAX_SLOTS


static func _name(slot: int) -> String:
	return "slot-%02d" % slot


func _root(create: bool) -> DirAccess:
	var user := DirAccess.open("user://")
	if not user or user.is_link(FOLDER) or user.file_exists(FOLDER):
		error = "Recording folder unavailable."
		return null
	if not user.dir_exists(FOLDER):
		if not create:
			return null
		if user.make_dir(FOLDER) != OK:
			error = "Could not create the recording folder."
			return null
	var root := DirAccess.open("user://" + FOLDER)
	if not root:
		error = "Could not read the recording folder."
	return root


# Refuse links, unknown contents and unreadable files. Never count an
# inaccessible slot as free space, and never remove a directory recursively.
static func _entry(root: DirAccess, slot: int) -> Dictionary:
	var name := _name(slot)
	var protected_slot := {"bytes": -1}
	if root.is_link(name) or root.file_exists(name):
		return protected_slot
	if not root.dir_exists(name):
		return {}
	var dir := DirAccess.open(root.get_current_dir().path_join(name))
	if not dir:
		return protected_slot
	dir.include_hidden = true
	if not dir.get_directories().is_empty():
		return protected_slot
	var files := dir.get_files()
	var total := 0
	for file in files:
		if file not in [COMMITTED, STAGED] or dir.is_link(file):
			return protected_slot
		var stream := FileAccess.open(dir.get_current_dir().path_join(file), FileAccess.READ)
		if not stream:
			return protected_slot
		total += stream.get_length()
		stream.close()
	return {"bytes": total, "dir": dir, "files": files}


static func _read(dir: DirAccess, name: String, output = null) -> Dictionary:
	if name not in [COMMITTED, STAGED] or dir.is_link(name):
		return {}
	var file := FileAccess.open(dir.get_current_dir().path_join(name), FileAccess.READ)
	if not file:
		return {}
	var meta := Recording._read_stream(file, output)
	file.close()
	return meta


static func _describe(root: DirAccess, slot: int, output = null) -> Dictionary:
	var entry := _entry(root, slot)
	if entry.is_empty():
		return {}
	var row := {"slot": slot, "bytes": entry.bytes, "available": false,
			"recovered": false, "deletable": entry.bytes >= 0, "status": "damaged"}
	if not row.deletable:
		row.status = "protected"
		return row
	for file in [COMMITTED, STAGED]:
		if file not in entry.files:
			continue
		var meta := _read(entry.dir, file, output)
		if meta.is_empty():
			continue
		row.merge(meta)
		row.available = true
		row.recovered = file == STAGED
		row.status = "recovered" if row.recovered else "saved"
		break
	return row


func list_recordings() -> Array[Dictionary]:
	error = ""
	var items: Array[Dictionary] = []
	var root := _root(false)
	if root:
		for slot in range(1, MAX_SLOTS + 1):
			var row := _describe(root, slot)
			if not row.is_empty():
				items.append(row)
	return items


# Always validate the full recording before allowing playback or ghost
# alignment. A listing has no evidence of an observed arm transition.
func open(slot) -> Recording:
	error = ""
	if not _valid_slot(slot):
		error = "Choose a recording slot."
		return null
	var root := _root(false)
	var tape := Recording.new()
	if root and _describe(root, slot, tape).get("available", false):
		return tape
	if error.is_empty():
		error = "Could not open that recording. Its files have been left in place."
	return null


func save(tape) -> int:
	error = ""
	if not tape is Recording or tape.count < 2 or tape.count > Recording.MAX_COUNT:
		error = "Record a flight before saving."
		return -1
	# Never convert an unknown pad to code zero, reserved for custom starts.
	if not Recording._valid_launch(tape.location, tape.pad_id):
		error = "Unrecognized recording location or launch pad."
		return -1
	var root := _root(true)
	if not root:
		return -1
	var target := -1
	var used := 0
	for slot in range(1, MAX_SLOTS + 1):
		var entry := _entry(root, slot)
		if entry.is_empty():
			if target == -1:
				target = slot
		elif entry.bytes < 0:
			error = "Check the protected slot before saving."
			return -1
		else:
			used += entry.bytes
	if target < 0 or used + tape.byte_count() > MAX_BYTES:
		error = "Recording library full. Delete a recording to make room."
		return -1
	# Claim a previously absent directory. A competing save cannot quietly
	# replace a recording which appeared during the capacity check.
	var name := _name(target)
	if root.make_dir(name) != OK:
		error = "Could not reserve a recording slot."
		return -1
	var reserved := _entry(root, target)
	if reserved.get("bytes", -1) != 0 or not reserved.files.is_empty():
		error = "Recording slot changed. Refresh the library."
		return -1
	var dir: DirAccess = reserved.dir
	var file := FileAccess.open(dir.get_current_dir().path_join(STAGED), FileAccess.WRITE)
	if not file:
		error = "Could not start the recording save."
		return -1
	var complete: bool = tape._write_stream(file)
	file.close()
	if not complete or _read(dir, STAGED).is_empty():
		error = "Could not verify the recording. The interrupted slot was kept."
		return -1
	if dir.file_exists(COMMITTED) or dir.is_link(COMMITTED) or dir.rename(STAGED, COMMITTED) != OK:
		error = "Save interrupted. Check the library for a recovered recording."
		return -1
	return target


# The caller must present a user confirmation for this exact slot.
func erase(slot, confirmed = false) -> bool:
	error = ""
	if not _valid_slot(slot) or not is_same(confirmed, true):
		error = "Confirm the recording slot before deleting."
		return false
	var root := _root(false)
	if not root:
		if error.is_empty():
			error = "Recording no longer available."
		return false
	var entry := _entry(root, slot)
	if entry.get("bytes", -1) < 0:
		error = "Cannot delete a missing or protected slot."
		return false
	var dir: DirAccess = entry.dir
	for file in [STAGED, COMMITTED]:
		if file in entry.files and (dir.is_link(file) or dir.remove(file) != OK):
			error = "Could not finish deleting the recording."
			return false
	if root.remove(_name(slot)) != OK:
		error = "Could not remove the empty recording slot."
		return false
	return true

