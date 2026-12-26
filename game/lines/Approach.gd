extends RefCounted
## The introductory lines start facing north on level pads. Fly one
## repeatable throttle and pitch sequence through each set of landmarks.
## These are synthetic stick inputs. The virtual controller computes the pose.
const Tape=preload("res://lines/StickTape.gd")
const EVENTS=[
	[0,Vector4.ZERO],
	[400,Vector4(0,0,0,.45)],
	[680,Vector4(0,.5,0,.33)],
	[860,Vector4(0,0,0,.255)],
	[2050,Vector4(0,0,0,.313)],
	[3800,Vector4(0,0,0,.364)],
	[5450,Vector4(0,0,0,.410)],
	[9050,Vector4(0,0,0,.426)],
	[11200,Vector4(0,0,0,.435)],
	[14600,Vector4(0,0,0,.438)]
]
const LINES={
	"Tideway":["Tideway/tide_cranes","Crane alley",15300,[
		[0,"Lift between the rails"],[2400,"Centre the orange arch"],
		[6100,"Keep the ship on your right"],[8900,"Pass under the second crane"],
		[10900,"Hold the centre for crane three"],[13800,"Exit over the quay"]]],
	"Mesa":["Mesa/wash","Double arch",17300,[
		[0,"Lift into the wash"],[3000,"Aim through the sandstone arch"],
		[7300,"Find the central railway bay"],[9400,"Stay low beneath the rails"],
		[11600,"Hold the smaller opening"],[15500,"Exit along the wash"]]],
	"Meridian":["Meridian/ribbon","Art walk",11900,[
		[0,"Lift over the centre stripe"],[2400,"Align the three rings"],
		[5200,"Hold height through the sculpture"],[6700,"Aim below the lowest bridge"],
		[9400,"Keep the towers either side"],[10400,"Skim below the elevated track"]]],
	"Violet":["Violet/prism","Prism pass",15300,[
		[0,"Lift from Prism Walk"],[2200,"Line up the folded lights"],
		[5450,"Hold the centre through all three"],[6900,"Fly under the skyrail"],
		[8700,"Thread the sunburst"],[11100,"Aim through the low arch"],
		[13700,"Leave room to brake"]]]
}
var PAD:String
var title:String
var DURATION_MS:int
var cues:Array

func _init(key:String):
	var line=LINES[key]
	PAD=line[0]
	title=line[1]
	DURATION_MS=line[2]
	cues=line[3]

func sticks(t:int) -> Vector4:
	if t<0 or t>=DURATION_MS:return Vector4.ZERO
	return EVENTS[Tape.segment(EVENTS,t)][1]

func advance(core:Object,first:int,stop:int) -> bool:
	return Tape.advance(core,EVENTS,DURATION_MS,first,stop)
