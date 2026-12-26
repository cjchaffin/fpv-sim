extends RefCounted
## Optional, read-only Betaflight App host. The independent firmware bridge
## owns the WebSocket. Only poll this object while the controller page is open.

const ADDRESS := "127.0.0.1"
const PORT := 53761
const AUTHORITY := "127.0.0.1:53761"
const ORIGIN := "http://" + AUTHORITY
const CONNECT := "connect=ws%3A%2F%2F127.0.0.1%3A5761"
const MAX_CLIENTS := 12
const MAX_ACCEPTS := 6
const MAX_HEADER := 16384
const CHUNK := 262144
const POLL_US := 2000
# The upstream Vue bundle compiles #main-wrapper when it mounts. Permit
# that compilation only in this local page, with no off-origin script loads.
const CSP := "default-src 'none'; script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://127.0.0.1:5761 blob: data:; worker-src 'self' blob:; img-src 'self' blob: data:; font-src 'self' data:; media-src 'self' blob: data:; manifest-src 'self'; frame-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'"
const POLICY := "serial=(), usb=(), hid=(), bluetooth=(), midi=(), camera=(), microphone=(), geolocation=(), gamepad=()"
const MIME := {
	"html":"text/html; charset=utf-8", "css":"text/css; charset=utf-8",
	"js":"text/javascript; charset=utf-8", "json":"application/json",
	"webmanifest":"application/manifest+json", "gltf":"model/gltf+json",
	"svg":"image/svg+xml", "ico":"image/x-icon", "png":"image/png",
	"jpg":"image/jpeg", "woff":"font/woff", "woff2":"font/woff2",
	"txt":"text/plain; charset=utf-8",
}


class Client:
	var peer: StreamPeerTCP
	var request := PackedByteArray()
	var queue: Array[PackedByteArray] = []
	var sent := 0
	var head_only := false
	var opened := Time.get_ticks_msec()
	var progress := opened

	func _init(connection: StreamPeerTCP) -> void:
		peer = connection
		peer.set_no_delay(true)


var url := ""
var error := ""
var _server := TCPServer.new()
var _files := {}
var _clients: Array[Client] = []


func start(absolute_zip_path: String) -> bool:
	stop()
	error = ""
	if not absolute_zip_path.is_absolute_path() or not FileAccess.file_exists(absolute_zip_path):
		error = "Betaflight-App.zip is missing beside the simulator."
		return false
	if _server.listen(PORT,ADDRESS) != OK:
		error = "Local App port 53761 is busy. Close the other session and retry."
		return false
	if not _load(absolute_zip_path):
		stop()
		error = "Could not load the bundled Betaflight App. Check the installed ZIP."
		return false
	url = ORIGIN + "/?" + CONNECT
	return true


func _load(path: String) -> bool:
	# Only the supplied, packaged ZIP is opened. Keep the static files in RAM
	# for this session so no request triggers disk I/O or a filesystem lookup.
	var zip := ZIPReader.new()
	if zip.open(path) != OK:
		return false
	var names := zip.get_files()
	var valid := names.size() <= 1024 and names.has("index.html") and names.has("LICENSE")
	var size := 0
	for name in names:
		if not valid:
			break
		if name == "sw.js" or name.begins_with("workbox-") or name == "_redirects":
			continue
		if name.is_empty() or name.begins_with("/") or name.contains("..") or name.contains("\\") or _files.has(name):
			valid = false
			break
		var data := zip.read_file(name)
		size += data.size()
		valid = data.size() > 0 and data.size() <= 4194304 and size <= 67108864
		if valid:
			_files[name] = data
	zip.close()
	return valid


func stop() -> void:
	_server.stop()
	for client in _clients:
		client.peer.disconnect_from_host()
	_clients.clear()
	_files.clear()
	url = ""


func poll() -> void:
	if not _server.is_listening():
		return
	var until := Time.get_ticks_usec() + POLL_US
	for i in MAX_ACCEPTS:
		if not _server.is_connection_available():
			break
		var peer := _server.take_connection()
		if not peer:
			break
		if _clients.size() >= MAX_CLIENTS or peer.get_connected_host() != ADDRESS:
			peer.disconnect_from_host()
		else:
			_clients.append(Client.new(peer))
	# Rotate the queue even when a slow reader exhausts this frame's budget.
	var count := _clients.size()
	for i in count:
		var client: Client = _clients.pop_front()
		if _advance(client):
			_clients.append(client)
		else:
			client.peer.disconnect_from_host()
		if Time.get_ticks_usec() >= until:
			break


func _advance(c: Client) -> bool:
	var now := Time.get_ticks_msec()
	if now-c.opened > 20000 or now-c.progress > 5000:
		return false
	if c.peer.poll() != OK or c.peer.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return false
	if c.queue.is_empty():
		if now-c.opened > 3000:
			return false
		var available := c.peer.get_available_bytes()
		if available <= 0:
			return true
		var read := c.peer.get_partial_data(mini(available, MAX_HEADER-c.request.size()))
		if read[0] != OK:
			return false
		c.request.append_array(read[1])
		var header := c.request.get_string_from_ascii()
		var end := header.find("\r\n\r\n")
		if c.request.has(0):
			_fail(c,"400 Bad Request")
		elif end >= 0:
			_request(c,header.left(end))
		elif c.request.size() >= MAX_HEADER:
			_fail(c,"431 Request Header Fields Too Large")
		else:
			return true
	# At most one header and one bounded body slice per connection per poll.
	for part in 2:
		if c.queue.is_empty():
			return false
		var bytes: PackedByteArray = c.queue[0]
		var block := bytes.slice(c.sent,mini(c.sent+CHUNK,bytes.size()))
		var sent := c.peer.put_partial_data(block)
		if sent[0] == ERR_BUSY:
			return true
		if sent[0] != OK:
			return false
		if sent[1] > 0:
			c.progress = now
		c.sent += sent[1]
		if c.sent < bytes.size():
			return true
		c.sent = 0
		c.queue.pop_front()
	return not c.queue.is_empty()


func _request(c: Client, raw: String) -> void:
	var lines := raw.split("\r\n")
	var request := lines[0].split(" ")
	if request.size() != 3 or request[2] not in ["HTTP/1.1","HTTP/1.0"]:
		_fail(c,"400 Bad Request")
		return
	c.head_only = request[0] == "HEAD"
	if not c.head_only and request[0] != "GET":
		_fail(c,"405 Method Not Allowed")
		return
	var host := ""
	for i in range(1,lines.size()):
		var pos := lines[i].find(":")
		if pos < 1:
			_fail(c,"400 Bad Request")
			return
		var key := lines[i].left(pos).to_lower()
		var value := lines[i].substr(pos+1).strip_edges()
		if key == "host":
			if host != "" or value != AUTHORITY:
				_fail(c,"403 Forbidden")
				return
			host = value
		if (key == "origin" and value != ORIGIN) or key == "service-worker" or (key == "sec-fetch-dest" and value == "serviceworker"):
			_fail(c,"403 Forbidden")
			return
		if key == "transfer-encoding" or (key == "content-length" and value != "0"):
			_fail(c,"400 Bad Request")
			return
	if host.is_empty() or not request[1].begins_with("/"):
		_fail(c,"400 Bad Request")
		return
	# Exact, case-sensitive ZIP keys. No URL decoding, directory listing,
	# redirects, uploads, proxy requests or fallback to the local filesystem.
	var target := request[1].substr(1).split("?",true,1)
	var name := "index.html" if target[0].is_empty() else target[0]
	if name == "index.html" and target.size() > 1 and target[1] != CONNECT:
		_fail(c,"403 Forbidden")
		return
	if not _files.has(name):
		_fail(c,"404 Not Found")
		return
	var mime: String = MIME.get(name.get_extension(), "application/octet-stream")
	if name == "LICENSE":
		mime = MIME.txt
	_reply(c,"200 OK",mime,_files[name])


func _fail(c: Client, code: String) -> void:
	_reply(c,code,MIME.txt,(code+"\n").to_ascii_buffer())


func _reply(c: Client, code: String, mime: String, body: PackedByteArray) -> void:
	var head := "HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n" % [code,mime,body.size()]
	head += "Connection: close\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\n"
	head += "X-Content-Type-Options: nosniff\r\nCross-Origin-Resource-Policy: same-origin\r\n"
	head += "Content-Security-Policy: " + CSP + "\r\nPermissions-Policy: " + POLICY + "\r\n"
	if code.begins_with("405"):
		head += "Allow: GET, HEAD\r\n"
	c.queue.append((head+"\r\n").to_ascii_buffer())
	if not c.head_only and not body.is_empty():
		c.queue.append(body)
