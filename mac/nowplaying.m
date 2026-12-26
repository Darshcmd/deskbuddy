// What is playing: one JSON line each time macOS says it changed, {title, artist, player, playing, dbm} and, with a new cover, {art: base64 JPEG}.
// Only Apple's own programs may ask, so /usr/bin/perl loads this (laptop/platforms/macsense.py). It sleeps in between and ends when its input closes.
#import <AppKit/AppKit.h>
#import <CoreWLAN/CoreWLAN.h>
#import <dlfcn.h>

static void (*getInfo)(dispatch_queue_t, void (^)(CFDictionaryRef));
static void (*getPlaying)(dispatch_queue_t, void (^)(Boolean));
static void (*getClient)(dispatch_queue_t, void (^)(id));
static NSString *(*clientName)(id), *(*clientBundle)(id);
static NSString *shown = @"";
static int turn;

static NSString *cover(NSData *data) {  // 240 pixels: small enough for Bluetooth
    NSImage *image = [[NSImage alloc] initWithData:data];
    if (!image || image.size.width < 1) return @"";
    NSBitmapImageRep *r = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL pixelsWide:240 pixelsHigh:240 bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES
        isPlanar:NO colorSpaceName:NSCalibratedRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    CGFloat w = image.size.width, h = image.size.height, side = MIN(w, h);
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithBitmapImageRep:r];
    [image drawInRect:NSMakeRect(0, 0, 240, 240) fromRect:NSMakeRect((w - side) / 2, (h - side) / 2, side, side) operation:NSCompositingOperationCopy fraction:1];
    [NSGraphicsContext restoreGraphicsState];
    return [[r representationUsingType:NSBitmapImageFileTypeJPEG properties:@{NSImageCompressionFactor: @0.8}] base64EncodedStringWithOptions:0];
}

static void say(NSDictionary *info, BOOL playing, NSString *player) {
    NSMutableDictionary *now = [@{@"playing": @(playing), @"player": player ?: @""} mutableCopy];
    id title = info[@"kMRMediaRemoteNowPlayingInfoTitle"], artist = info[@"kMRMediaRemoteNowPlayingInfoArtist"], data = info[@"kMRMediaRemoteNowPlayingInfoArtworkData"];
    if ([title isKindOfClass:NSString.class]) now[@"title"] = title;
    if ([artist isKindOfClass:NSString.class]) now[@"artist"] = artist;
    NSInteger dbm = CWWiFiClient.sharedWiFiClient.interface.rssiValue;
    if (dbm) now[@"dbm"] = @(dbm);
    NSString *id_ = [data isKindOfClass:NSData.class] && [data length] ? [NSString stringWithFormat:@"%@/%lu", title, [data length]] : @"";
    if (![id_ isEqual:shown]) { shown = id_; now[@"art"] = id_.length ? cover(data) : @""; }
    NSMutableData *line = [[NSJSONSerialization dataWithJSONObject:now options:0 error:nil] mutableCopy];
    [line appendBytes:"\n" length:1];
    if (write(1, line.bytes, line.length) < 0) exit(0);
}

static void look(void) {
    int mine = ++turn;  // several notices come at once: answer the last
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 300 * NSEC_PER_MSEC), dispatch_get_main_queue(), ^{
        if (mine != turn) return;
        getInfo(dispatch_get_main_queue(), ^(CFDictionaryRef raw) {
            NSDictionary *info = [(__bridge NSDictionary *)raw copy];
            getPlaying(dispatch_get_main_queue(), ^(Boolean playing) {
                getClient(dispatch_get_main_queue(), ^(id client) {
                    NSString *name = client ? clientName(client) : nil;
                    if (client && !name.length) name = [NSRunningApplication runningApplicationsWithBundleIdentifier:clientBundle(client) ?: @""].firstObject.localizedName;
                    say(info, playing, name);
                });
            });
        });
    });
}

__attribute__((visibility("default"))) void deskbuddy_nowplaying(void) {
    void *m = dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote", RTLD_NOW);
    void (*listen)(dispatch_queue_t) = dlsym(m, "MRMediaRemoteRegisterForNowPlayingNotifications");
    getInfo = dlsym(m, "MRMediaRemoteGetNowPlayingInfo"); getPlaying = dlsym(m, "MRMediaRemoteGetNowPlayingApplicationIsPlaying");
    getClient = dlsym(m, "MRMediaRemoteGetNowPlayingClient"); clientName = dlsym(m, "MRNowPlayingClientGetDisplayName"); clientBundle = dlsym(m, "MRNowPlayingClientGetBundleIdentifier");
    if (!listen || !getInfo || !getPlaying || !getClient || !clientName || !clientBundle) exit(1);
    listen(dispatch_get_main_queue());
    for (NSString *n in @[@"kMRMediaRemoteNowPlayingInfoDidChangeNotification", @"kMRMediaRemoteNowPlayingApplicationIsPlayingDidChangeNotification", @"kMRMediaRemoteNowPlayingApplicationDidChangeNotification"])
        [NSNotificationCenter.defaultCenter addObserverForName:n object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *_) { look(); }];
    dispatch_source_t in = dispatch_source_create(DISPATCH_SOURCE_TYPE_READ, 0, 0, dispatch_get_main_queue());
    dispatch_source_set_event_handler(in, ^{ char b[64]; if (read(0, b, 64) <= 0) exit(0); look(); });  // a line asks for a fresh look
    dispatch_resume(in);
    look();
    CFRunLoopRun();
}
