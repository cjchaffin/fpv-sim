extends RefCounted
## Pull one fresh in-process game snapshot per physics step. Never sample a device.
enum Phase { IDLE, CENTER, MOVE, READY }
var phase := Phase.IDLE
var last_frame := -1
var channels := Vector4.ZERO
var source: Callable

func _init(read: Callable):
	source = read

func reset():
	phase = Phase.IDLE
	channels = Vector4.ZERO
	# Keep the watermark across pauses and retries to reject stale samples.

func poll() -> bool:
	if not source.is_valid():
		return false
	var snapshot = source.call()
	if not snapshot is Dictionary:
		return false
	var frame = snapshot.get("frame")
	if not frame is int or frame <= last_frame:
		return false
	# Even a failed sample consumes its ID. A retry cannot replay that frame.
	last_frame = frame
	var axes = snapshot.get("sticks")
	if not is_same(snapshot.get("ok"), true) or not axes is Vector4 or not axes.is_finite():
		return false
	if axes != axes.clampf(-1, 1) or axes.w < 0:
		return false
	if phase in [Phase.IDLE, Phase.CENTER]:
		var centered := Vector3(axes.x, axes.y, axes.z).length() <= 0.02
		if phase == Phase.IDLE and centered and axes.w <= 0.02:
			phase = Phase.CENTER
		elif phase == Phase.CENTER and centered and absf(axes.w - 0.5) <= 0.01:
			phase = Phase.MOVE
		channels = Vector4(0, 0, 0, 0.5)
		return true
	channels = axes
	if Vector3(axes.x, axes.y, axes.z).length() <= 0.02:
		channels.x = 0
		channels.y = 0
		channels.z = 0
	if absf(axes.w - 0.5) <= 0.01:
		channels.w = 0.5
	if phase == Phase.MOVE and channels != Vector4(0, 0, 0, 0.5):
		phase = Phase.READY
	return true
