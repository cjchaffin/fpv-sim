#import <UIKit/UIKit.h>
#import <SceneKit/SceneKit.h>
#import <QuartzCore/QuartzCore.h>
#import <simd/simd.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "Demo.hpp"

static UIColor *Ink(void) { return [UIColor colorWithRed:.055 green:.078 blue:.095 alpha:1]; }
static UIColor *Lime(void) { return [UIColor colorWithRed:.73 green:.94 blue:.34 alpha:1]; }
static UIColor *Muted(void) { return [UIColor colorWithWhite:.76 alpha:1]; }
static UIColor *Color(uint32_t rgb) {
    return [UIColor colorWithRed:((rgb>>16)&255)/255. green:((rgb>>8)&255)/255.
                            blue:(rgb&255)/255. alpha:1];
}
static SCNVector3 V(float x, float y, float z) { return SCNVector3Make(x,y,z); }
static SCNNode *Box(SCNNode *parent, float x, float y, float z,
                    float w, float h, float d, UIColor *color, float glow=0) {
    SCNBox *shape = [SCNBox boxWithWidth:w height:h length:d chamferRadius:0];
    shape.firstMaterial.diffuse.contents = color;
    if (glow > 0) {
        shape.firstMaterial.emission.contents = color;
        shape.firstMaterial.emission.intensity = glow;
    }
    SCNNode *node = [SCNNode nodeWithGeometry:shape];
    node.position = V(x,y,z);
    [parent addChildNode:node];
    return node;
}
static void Number(SCNNode *parent, NSString *text, float x, float y, float z) {
    SCNText *glyph = [SCNText textWithString:text extrusionDepth:.01];
    glyph.font = [UIFont monospacedSystemFontOfSize:1 weight:UIFontWeightBold];
    glyph.flatness = .1;
    glyph.firstMaterial.diffuse.contents = Lime();
    glyph.firstMaterial.emission.contents = Lime();
    glyph.firstMaterial.emission.intensity = .25;
    SCNNode *node = [SCNNode nodeWithGeometry:glyph];
    SCNVector3 lo, hi;
    [node getBoundingBoxMin:&lo max:&hi];
    node.pivot = SCNMatrix4MakeTranslation((lo.x+hi.x)*.5, 0, 0);
    node.position = V(x,y,z);
    [parent addChildNode:node];
}
static SCNScene *TrainingField(void) {
    SCNScene *scene = [SCNScene scene];
    scene.background.contents = Color(0x91a8b3);
    scene.fogColor = Color(0x91a8b3);
    scene.fogStartDistance = 65;
    scene.fogEndDistance = 190;
    SCNNode *root = scene.rootNode;
    Box(root,0,-.13,0,450,.25,450,Color(0x354a46));
    UIColor *grid = Color(0x52645b);
    for (int i=-20;i<=20;i++) {
        float p = i*10.f;
        Box(root,p,.006,0,.035,.012,400,grid);
        Box(root,0,.006,p,400,.012,.035,grid);
    }
    // A marked launch pad and range ticks give scale near the start.
    Box(root,0,.018,0,3,.025,3,Color(0x293431));
    for (int side=-1;side<=1;side+=2) {
        Box(root,side*1.38,.038,0,.08,.018,2.8,Lime());
        Box(root,0,.038,side*1.38,2.8,.018,.08,Lime());
    }
    Box(root,-.48,.04,0,.12,.018,1.2,Muted());
    Box(root,.48,.04,0,.12,.018,1.2,Muted());
    Box(root,0,.04,0,1,.018,.12,Muted());
    const float gates[][2] = {{0,-12},{0,-26},{9,-39},{23,-43},{36,-32},{34,-15},{20,-5}};
    for (int i=0;i<7;i++) {
        SCNNode *gate = [SCNNode node];
        gate.position = V(gates[i][0],0,gates[i][1]);
        // Orient the opening toward the next leg.
        int next = (i+1)%7;
        float dx = gates[next][0]-gates[i][0], dz = gates[next][1]-gates[i][1];
        gate.eulerAngles = V(0,std::atan2(-dx,-dz),0);
        [root addChildNode:gate];
        UIColor *frame = i==0 ? Lime() : Color(0x80c8b9);
        for (int s=-1;s<=1;s+=2) {
            Box(gate,s*2.5,1.55,0,.22,3.1,.28,frame,.18);
            Box(gate,s*2.5,.10,0,.7,.2,.75,Ink());
            for (int k=0;k<3;k++)
                Box(gate,s*2.5,.55+k*.85,.155,.24,.16,.035,Ink());
        }
        Box(gate,0,3.12,0,5.22,.22,.28,frame,.18);
        Number(gate,[NSString stringWithFormat:@"%02d",i+1],0,3.32,.16);
        for (int k=1;k<=3;k++)
            Box(gate,0,.025,k*1.8,.12,.02,.6,Color(0x92a69a));
    }
    SCNNode *sun = [SCNNode node];
    sun.light = [SCNLight light];
    sun.light.type = SCNLightTypeDirectional;
    sun.light.intensity = 850;
    sun.eulerAngles = V(-.9,-.6,0);
    [root addChildNode:sun];
    SCNNode *ambient = [SCNNode node];
    ambient.light = [SCNLight light];
    ambient.light.type = SCNLightTypeAmbient;
    ambient.light.color = Color(0xc0d3da);
    ambient.light.intensity = 550;
    [root addChildNode:ambient];
    return scene;
}

typedef void (^StickChange)(float x, float y, BOOL cancelled);
@interface TouchStick : UIView
- (void)clear;
@property(nonatomic,copy) StickChange change;
@property(nonatomic) BOOL throttle;
@property(nonatomic) float stickX;
@property(nonatomic) float stickY;
@end
@implementation TouchStick {
    UITouch *_touch;
}
- (instancetype)initWithFrame:(CGRect)frame {
    if ((self=[super initWithFrame:frame])) {
        self.backgroundColor = UIColor.clearColor;
        self.multipleTouchEnabled = YES;
        self.opaque = NO;
        self.contentMode = UIViewContentModeRedraw;
    }
    return self;
}
- (void)drawRect:(CGRect)rect {
    (void)rect;
    CGFloat r = MIN(self.bounds.size.width,self.bounds.size.height)*.41;
    CGPoint c = CGPointMake(CGRectGetMidX(self.bounds),CGRectGetMidY(self.bounds));
    CGContextRef ctx = UIGraphicsGetCurrentContext();
    CGContextSetFillColorWithColor(ctx,[Ink() colorWithAlphaComponent:.61].CGColor);
    CGContextFillEllipseInRect(ctx,CGRectMake(c.x-r,c.y-r,2*r,2*r));
    CGContextSetStrokeColorWithColor(ctx,[Muted() colorWithAlphaComponent:.65].CGColor);
    CGContextSetLineWidth(ctx,1);
    CGContextStrokeEllipseInRect(ctx,CGRectMake(c.x-r,c.y-r,2*r,2*r));
    CGContextMoveToPoint(ctx,c.x-r,c.y); CGContextAddLineToPoint(ctx,c.x+r,c.y);
    CGContextMoveToPoint(ctx,c.x,c.y-r); CGContextAddLineToPoint(ctx,c.x,c.y+r);
    CGContextStrokePath(ctx);
    CGFloat x = c.x + self.stickX*r*.78;
    CGFloat y = self.throttle ? c.y + (1-2*self.stickY)*r*.78 : c.y-self.stickY*r*.78;
    CGContextSetFillColorWithColor(ctx,Lime().CGColor);
    CGContextFillEllipseInRect(ctx,CGRectMake(x-9,y-9,18,18));
}
- (void)updateTouch:(UITouch *)touch {
    CGPoint p = [touch locationInView:self];
    float r = MIN(self.bounds.size.width,self.bounds.size.height)*.41;
    if (r <= 0) return;
    float x = std::clamp(float((p.x-CGRectGetMidX(self.bounds))/r),-1.f,1.f);
    float y = std::clamp(float((CGRectGetMidY(self.bounds)-p.y)/r),-1.f,1.f);
    self.stickX = x;
    self.stickY = self.throttle ? (y+1)*.5f : y;
    if (self.change) self.change(self.stickX,self.stickY,NO);
    [self setNeedsDisplay];
}
- (void)touchesBegan:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    (void)event;
    if (!_touch) { _touch = touches.anyObject; [self updateTouch:_touch]; }
}
- (void)touchesMoved:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    (void)event;
    if (_touch && [touches containsObject:_touch]) [self updateTouch:_touch];
}
- (void)finish:(NSSet<UITouch *> *)touches cancelled:(BOOL)cancelled {
    if (!_touch || ![touches containsObject:_touch]) return;
    _touch = nil;
    self.stickX = 0;
    if (!self.throttle || cancelled) self.stickY = 0;
    if (self.change) self.change(0,self.stickY,cancelled);
    [self setNeedsDisplay];
}
- (void)touchesEnded:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    (void)event; [self finish:touches cancelled:NO];
}
- (void)touchesCancelled:(NSSet<UITouch *> *)touches withEvent:(UIEvent *)event {
    (void)event; [self finish:touches cancelled:YES];
}
- (void)clear {
    _touch = nil; self.stickX = 0; self.stickY = 0; [self setNeedsDisplay];
}
@end

@interface CockpitController : UIViewController
- (void)activate;
- (void)deactivate;
- (void)disarm;
- (void)resetFlight;
- (void)placeCamera;
@end
@implementation CockpitController {
    SCNView *_sceneView;
    SCNNode *_camera;
    UIView *_overlay;
    TouchStick *_left, *_right;
    UILabel *_status, *_brand, *_hint;
    UIButton *_armButton, *_resetButton, *_demoButton;
    CADisplayLink *_link;
    CFTimeInterval _last;
    double _waiting;
    Demo _sequence;
    BOOL _automated, _attempted;
    float _roll, _pitch, _yaw, _throttle;
    BOOL _opened, _armed, _demo, _active;
    PilotState _state;
}
- (BOOL)prefersStatusBarHidden { return YES; }
- (BOOL)prefersHomeIndicatorAutoHidden { return YES; }
- (UIInterfaceOrientationMask)supportedInterfaceOrientations { return UIInterfaceOrientationMaskLandscape; }
- (BOOL)shouldAutorotate { return YES; }
- (UILabel *)label:(NSString *)text size:(CGFloat)size color:(UIColor *)color {
    UILabel *v = [[UILabel alloc] init];
    v.text = text; v.textColor = color;
    v.font = [UIFont monospacedSystemFontOfSize:size weight:UIFontWeightSemibold];
    v.userInteractionEnabled = NO;
    return v;
}
- (UIButton *)button:(NSString *)text action:(SEL)action {
    UIButton *b = [UIButton buttonWithType:UIButtonTypeSystem];
    [b setTitle:text forState:UIControlStateNormal];
    [b setTitleColor:Lime() forState:UIControlStateNormal];
    b.titleLabel.font = [UIFont monospacedSystemFontOfSize:13 weight:UIFontWeightBold];
    b.backgroundColor = [Ink() colorWithAlphaComponent:.85];
    b.layer.cornerRadius = 9;
    [b addTarget:self action:action forControlEvents:UIControlEventTouchUpInside];
    return b;
}
- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = Ink();
    _sceneView = [[SCNView alloc] initWithFrame:self.view.bounds];
    _sceneView.scene = TrainingField();
    _sceneView.antialiasingMode = SCNAntialiasingModeMultisampling2X;
    _sceneView.userInteractionEnabled = NO;
    _sceneView.playing = YES;
    _sceneView.preferredFramesPerSecond = 60;
    [self.view addSubview:_sceneView];
    _camera = [SCNNode node];
    _camera.camera = [SCNCamera camera];
    _camera.camera.fieldOfView = 75;
    _camera.camera.zNear = .035;
    _camera.camera.zFar = 300;
    [_sceneView.scene.rootNode addChildNode:_camera];
    _sceneView.pointOfView = _camera;
    _overlay = [[UIView alloc] initWithFrame:self.view.bounds];
    _overlay.backgroundColor = UIColor.clearColor;
    _overlay.multipleTouchEnabled = YES;
    [self.view addSubview:_overlay];
    _left = [[TouchStick alloc] init];
    _left.throttle = YES;
    _right = [[TouchStick alloc] init];
    __weak CockpitController *weakSelf = self;
    _left.change = ^(float x,float y,BOOL cancelled) {
        CockpitController *s = weakSelf;
        if (!s) return;
        if (s->_demo) [s disarm];
        s->_yaw=x; s->_throttle=y;
        if (cancelled) [s disarm];
    };
    _right.change = ^(float x,float y,BOOL cancelled) {
        CockpitController *s = weakSelf;
        if (!s) return;
        if (s->_demo) [s disarm];
        s->_roll=x; s->_pitch=y;
        if (cancelled) [s disarm];
    };
    [_overlay addSubview:_left]; [_overlay addSubview:_right];
    _brand = [self label:@"KILN  /  K5  •  TRAINING" size:14 color:Lime()];
    _status = [self label:@"OFFLINE" size:13 color:UIColor.whiteColor];
    _status.adjustsFontSizeToFitWidth = YES;
    _hint = [self label:@"L THR/YAW   R ROLL/PITCH" size:11 color:Muted()];
    _armButton = [self button:@"ARM" action:@selector(toggleArm)];
    _resetButton = [self button:@"RESET" action:@selector(resetFlight)];
    _demoButton = [self button:@"DEMO" action:@selector(startDemo)];
    for (UIView *v in @[_brand,_status,_hint,_armButton,_resetButton,_demoButton]) [_overlay addSubview:v];
    [self placeCamera];
}
- (void)viewDidLayoutSubviews {
    [super viewDidLayoutSubviews];
    _sceneView.frame = self.view.bounds;
    _overlay.frame = self.view.bounds;
    CGRect safe = UIEdgeInsetsInsetRect(self.view.bounds,self.view.safeAreaInsets);
    CGFloat w=CGRectGetWidth(safe), h=CGRectGetHeight(safe);
    CGFloat size=MIN(190,MIN(h*.42,w*.24));
    CGFloat x=CGRectGetMinX(safe), y=CGRectGetMinY(safe);
    _left.frame=CGRectMake(x+5,y+h-size-17,size,size);
    _right.frame=CGRectMake(x+w-size-5,y+h-size-17,size,size);
    _brand.frame=CGRectMake(x+12,y+4,w*.49-16,25);
    _status.textAlignment=NSTextAlignmentRight;
    _status.frame=CGRectMake(x+w*.5,y+4,w*.5-12,25);
    CGFloat bw=MIN(82,(w-2*size-32)/3);
    bw=MAX(48,bw);
    CGFloat bx=x+w*.5-(3*bw+12)*.5;
    CGFloat by=y+h-48;
    _armButton.frame=CGRectMake(bx,by,bw,40);
    _resetButton.frame=CGRectMake(bx+bw+6,by,bw,40);
    _demoButton.frame=CGRectMake(bx+2*(bw+6),by,bw,40);
    _hint.textAlignment=NSTextAlignmentCenter;
    _hint.frame=CGRectMake(x+size,y+h-76,w-2*size,23);
}
- (void)disarm {
    _waiting=0;
    _armed=NO; _demo=NO; _throttle=0; _yaw=0; _roll=0; _pitch=0;
    [_left clear]; [_right clear];
    [_armButton setTitle:@"ARM" forState:UIControlStateNormal];
    [_demoButton setTitle:@"DEMO" forState:UIControlStateNormal];
    if (_opened) _state=pilot_frame(.001,0,0,0,0,0);
}
- (void)resetFlight {
    [self disarm];
    if (_opened) { pilot_reset(); _state=pilot_frame(0,0,0,0,0,0); }
    _last=0;
    [self placeCamera];
}
- (void)toggleArm {
    if (_armed || _demo) { [self disarm]; return; }
    if (!_opened || !_state.ready || _state.error || _throttle>.01f ||
        fabsf(_roll)>.05f || fabsf(_pitch)>.05f || fabsf(_yaw)>.05f) return;
    _armed=YES;
    [_armButton setTitle:@"DISARM" forState:UIControlStateNormal];
}
- (void)startDemo {
    if (_demo) { [self resetFlight]; return; }
    if (!_opened) return;
    [self resetFlight];
    _demo=YES; _sequence=Demo{};
    [_demoButton setTitle:@"STOP" forState:UIControlStateNormal];
}
- (void)placeCamera {
    if (!_camera) return;
    simd_quatf q=simd_quaternion(_state.qx,_state.qy,_state.qz,_state.qw);
    if (!std::isfinite(_state.qx) || !std::isfinite(_state.qy) ||
        !std::isfinite(_state.qz) || !std::isfinite(_state.qw) ||
        simd_length(q.vector)<.001f)
        q=simd_quaternion(0.f,0.f,0.f,1.f);
    else q=simd_normalize(q);
    [SCNTransaction begin]; [SCNTransaction setDisableActions:YES];
    if (std::isfinite(_state.x) && std::isfinite(_state.y) && std::isfinite(_state.z))
        _camera.position=V(_state.x,_state.y+.085f,_state.z);
    // Apply camera tilt in the craft's local coordinates.
    _camera.simdOrientation=simd_mul(q,simd_quaternion(0.21f,simd_make_float3(1,0,0)));
    [SCNTransaction commit];
}
- (void)frame:(CADisplayLink *)link {
    if (!_active || !_opened) return;
    double dt = _last ? link.timestamp-_last : 1./60.;
    _last=link.timestamp;
    if (dt<=0 || dt>.1) {
        [self resetFlight];
        return;
    }
    if (_demo) {
        bool request=_armed;
        if (!_sequence.advance(dt,_state,request,_throttle)) {
            const BOOL landedSafe=!_state.armed && !_state.error && _state.ticks>=2800;
            const int ticks=_state.ticks;
            [self resetFlight];
            if (_automated) {
                _automated=NO;
                const BOOL reset=!_state.error && !_state.armed && !_state.ticks && _state.y==.065f;
                NSDictionary *result=@{@"armed":@(_sequence.armed),@"disarmed":@(landedSafe),
                    @"peak_y":@(_sequence.peak),@"ticks":@(ticks),@"reset":@(reset)};
                NSURL *folder=[NSFileManager.defaultManager URLsForDirectory:NSDocumentDirectory
                    inDomains:NSUserDomainMask].firstObject;
                NSData *payload=[NSJSONSerialization dataWithJSONObject:result options:0 error:nil];
                [payload writeToURL:[folder URLByAppendingPathComponent:@"demo.json"] atomically:YES];
            }
            return;
        }
        _armed=request;
    }
    _state=pilot_frame(dt,_roll,_pitch,_yaw,_throttle,_armed?1:0);
    _waiting=(_armed && !_state.armed) ? _waiting+dt : 0.;
    if (_state.error || _waiting>=.25) [self disarm];
    [self placeCamera];
    NSString *mode=_state.error ? @"FAULT" : (_state.armed ? @"ARMED" : (_armed ? @"ARMING" : (_state.ready ? @"READY" : @"CENTER")));
    _status.text=[NSString stringWithFormat:@"%@  %.1f m/s  %.1f V",mode,_state.speed,_state.volts];
    [_armButton setTitle:_armed?@"DISARM":@"ARM" forState:UIControlStateNormal];
}
- (void)activate {
    if (_active) return;
    [self loadViewIfNeeded];
    _active=YES;
    if (!_attempted) {
        _attempted=YES;
        _opened=pilot_open()==1;
        _automated=[NSProcessInfo.processInfo.arguments containsObject:@"--kiln-demo"];
        if (_automated) {
            dispatch_after(dispatch_time(DISPATCH_TIME_NOW,2*NSEC_PER_SEC),dispatch_get_main_queue(),^{
                if (self->_active && self->_automated) [self startDemo];
            });
        }
    }
    if (!_opened) { _status.text=@"PILOT OFFLINE"; return; }
    [self resetFlight];
    _link=[CADisplayLink displayLinkWithTarget:self selector:@selector(frame:)];
    [_link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
}
- (void)deactivate {
    _active=NO;
    [_link invalidate]; _link=nil;
    [self disarm];
    // The bridge can open only once per process. Keep it for the next scene.
    _automated=NO;
    _last=0;
}
@end

@interface KilnAppDelegate : UIResponder <UIApplicationDelegate>
@property(nonatomic,strong) CockpitController *cockpit;
@end
@implementation KilnAppDelegate
- (UIInterfaceOrientationMask)application:(UIApplication *)application supportedInterfaceOrientationsForWindow:(UIWindow *)window {
    (void)application; (void)window; return UIInterfaceOrientationMaskLandscape;
}
- (void)applicationWillTerminate:(UIApplication *)application {
    (void)application;
    [self.cockpit deactivate];
    pilot_close();
}
@end

@interface KilnScene : UIResponder <UIWindowSceneDelegate>
@property(nonatomic,strong) UIWindow *window;
@property(nonatomic,strong) CockpitController *cockpit;
@end
@implementation KilnScene
- (void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session
        options:(UISceneConnectionOptions *)options {
    (void)session; (void)options;
    KilnAppDelegate *app=(KilnAppDelegate *)UIApplication.sharedApplication.delegate;
    if (!app.cockpit) app.cockpit=[[CockpitController alloc] init];
    self.cockpit=app.cockpit;
    self.window=[[UIWindow alloc] initWithWindowScene:(UIWindowScene *)scene];
    self.window.rootViewController=self.cockpit;
    [self.window makeKeyAndVisible];
}
- (void)sceneDidBecomeActive:(UIScene *)scene { (void)scene; [self.cockpit activate]; }
- (void)sceneWillResignActive:(UIScene *)scene { (void)scene; [self.cockpit deactivate]; }
- (void)sceneDidDisconnect:(UIScene *)scene {
    (void)scene;
    [self.cockpit deactivate];
    self.window.rootViewController=nil;
    self.window=nil;
}
@end

int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc,argv,nil,NSStringFromClass(KilnAppDelegate.class)); }
}
