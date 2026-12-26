extends "res://site/WorldSource.gd"

# This file becomes site/World.gd in the isolated project only. Exercise
# Main.select_location() with deterministic success and failure responses.
func build(core,_render=true,index=0):
	if core.failed_location==index:return false
	location=index
	meta=core.maps[KEYS[index]]
	return true
