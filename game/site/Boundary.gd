extends RefCounted
## The rendered horizon continues well past each flight area. Give a
## pilot doing a fast pass more time to recover than one hovering at a gap.
const LIMIT=255.
const CEILING=183.
const BELOW=-4.
const PLANES=[Vector3.RIGHT,Vector3.LEFT,Vector3.BACK,Vector3.FORWARD,Vector3.UP]
const NAMES=["EAST EDGE","WEST EDGE","SOUTH EDGE","NORTH EDGE","HEIGHT LIMIT"]

static func outside(p:Vector3,limit:float=LIMIT) -> bool:
	return not p.is_finite() or absf(p.x)>limit or absf(p.z)>limit or p.y>CEILING or p.y<BELOW

static func cue(p:Vector3,v:Vector3,limit:float=LIMIT) -> String:
	if not p.is_finite() or not v.is_finite():return ""
	# Cheap early out in the middle of the site. The 64 m cap avoids a
	# warning on ordinary lines like the pull-out from the cooling tower.
	if maxf(absf(p.x),absf(p.z))<limit-64. and p.y<CEILING-64.:return ""
	var best=-1
	var margin=1.
	var metres=0
	for i in PLANES.size():
		var closing=v.dot(PLANES[i])
		if closing< -1.:continue
		var gap=(CEILING if i==4 else limit)-p.dot(PLANES[i])
		var fraction=gap/clampf(12.+closing*1.55,24.,64.)
		if fraction>=margin:continue
		margin=fraction
		metres=maxi(0,ceili(gap))
		best=i
	if best<0:return ""
	var hint="DESCEND" if best==4 else "TURN BACK"
	return "%s    /    %d m    /    %s"%[NAMES[best],metres,hint]
