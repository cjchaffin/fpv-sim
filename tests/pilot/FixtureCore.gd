class_name KilnCore
extends RefCounted

# Test-only replacement for the native extension. Never access a receiver or
# start a controller. Only values consumed by the menu views are needed.
var voltage=24.86
var fc={}
var fail_next_open=false
var created=0
var maps={}
var failed_location=-1

func interrupt():
	pass

func telemetry():
	return {"volts":voltage,"hover":.21}

func tick(_dt,_stick,_armed,_idle):
	pass

func firmware_state():
	return fc

func controller(action,path,_value):
	fc={"active":false,"ok":true,"available":true,"port":0}
	if action=="close":return fc
	assert(action=="open")
	if fail_next_open:
		fail_next_open=false
		fc.ok=false
		return fc
	# Synthetic, size-correct payloads only. A different fill for each first
	# open distinguishes a copied image from an accidental fresh controller.
	var root=OS.get_user_data_dir().replace("\\","/").to_lower()+"/aircraft/"
	assert(path.replace("\\","/").to_lower().begins_with(root))
	var file=path.path_join("controller.eeprom")
	if not FileAccess.file_exists(file):
		created+=1
		var payload=PackedByteArray()
		payload.resize(32768)
		payload.fill(created)
		var stream=FileAccess.open(file,FileAccess.WRITE)
		stream.store_buffer(payload)
		stream.close()
	fc.active=true
	return fc

func osd_delta(_width,_height,_first):
	return PackedByteArray()

func configure(_spec):
	pass

func reset_pad(p,yaw):
	reset(p,yaw)

func reset(_p,_yaw):
	pass
