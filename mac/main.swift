// deskbuddy's dashboard in its own window. Closing the window keeps the app running; the Dock icon brings it back.
import Cocoa
import CoreAudio
import IOBluetooth
import Network
import Speech
import WebKit

let page = URL(string: "http://127.0.0.1:8765/")!

final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate {
    var window: NSWindow!
    var web: WKWebView!

    func applicationDidFinishLaunching(_ note: Notification) {
        let bar = NSMenu(), appItem = NSMenuItem(), editItem = NSMenuItem(), app = NSMenu(), edit = NSMenu(title: "Edit")
        app.addItem(withTitle: "Reload", action: #selector(load), keyEquivalent: "r").target = self
        app.addItem(withTitle: "Close Window", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
        app.addItem(withTitle: "Quit deskbuddy", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        for (title, action, key) in [("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"),
                                     ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a")] {
            edit.addItem(withTitle: title, action: action, keyEquivalent: key)
        }
        appItem.submenu = app; editItem.submenu = edit
        bar.addItem(appItem); bar.addItem(editItem); bar.addItem(buddyMenu())
        NSApp.mainMenu = bar

        web = WKWebView(frame: .zero)
        web.navigationDelegate = self
        web.uiDelegate = self
        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1180, height: 780),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "deskbuddy"
        window.isReleasedWhenClosed = false
        window.contentView = web
        window.center()
        window.setFrameAutosaveName("deskbuddy")
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
        load()
    }

    // Buddy menu: what the tablet should do now. Each item carries the path and body of one POST to the bridge.
    func buddyMenu() -> NSMenuItem {
        let item = NSMenuItem(), menu = NSMenu(title: "Buddy")
        func add(_ to: NSMenu, _ title: String, _ path: String, _ body: [String: String] = [:], key: String = "") {
            let i = to.addItem(withTitle: title, action: #selector(send(_:)), keyEquivalent: key)
            i.target = self; i.representedObject = [path, body] as [Any]
        }
        func sub(_ title: String, _ key: String, _ items: [(String, String)]) {
            let i = menu.addItem(withTitle: title, action: nil, keyEquivalent: ""), m = NSMenu(title: title)
            for (label, id) in items { add(m, label, "buddy", [key: id]) }
            i.submenu = m
        }
        add(menu, "Use Tablet as Second Screen", "second-screen/start", key: "2")
        add(menu, "Stop Second Screen", "second-screen/stop")
        menu.addItem(.separator())
        menu.addItem(withTitle: "Say…", action: #selector(say), keyEquivalent: "s").target = self
        menu.addItem(withTitle: "Stick a Note…", action: #selector(note), keyEquivalent: "n").target = self
        add(menu, "Random Move", "buddy", ["clip": "random"], key: "d")
        sub("Move", "clip", [("Dance", "dance"), ("Disco", "disco"), ("Cheer", "cheer"), ("Laugh", "laugh"), ("Moonwalk", "moonwalk"), ("Rocket", "rocket"), ("Wizard", "wizard"), ("Party", "party"), ("Hearts", "hearts"), ("Rage", "rage")])
        sub("Mood", "mood", [("Automatic", "auto"), ("Happy", "happy"), ("Excited", "excited"), ("Cool", "cool"), ("Focused", "focus"), ("Calm", "calm"), ("Grumpy", "grumpy"), ("Sad", "sad"), ("Sleepy", "sleepy")])
        sub("Wear", "wear", [("Nothing", "none"), ("Shades", "shades"), ("Crown", "crown"), ("Santa Hat", "santa"), ("Beanie", "beanie"), ("Top Hat", "tophat")])
        item.submenu = menu
        return item
    }

    func post(_ path: String, _ body: [String: String]) {
        var r = URLRequest(url: page.appendingPathComponent(path))
        r.httpMethod = "POST"
        r.httpBody = try? JSONSerialization.data(withJSONObject: body)
        URLSession.shared.dataTask(with: r) { _, response, _ in
            if (response as? HTTPURLResponse)?.statusCode != 200 { DispatchQueue.main.async { NSSound.beep() } }
        }.resume()
    }

    @objc func send(_ i: NSMenuItem) {
        guard let v = i.representedObject as? [Any], let path = v[0] as? String, let body = v[1] as? [String: String] else { return }
        post(path, body)
    }

    @objc func say() { ask("What should he say?", "Say", "say") }
    @objc func note() { ask("Write a sticky note for the tablet", "Stick", "note") }

    func ask(_ question: String, _ button: String, _ key: String) {
        let a = NSAlert(), t = NSTextField(frame: NSRect(x: 0, y: 0, width: 280, height: 24))
        a.messageText = question; a.accessoryView = t
        a.addButton(withTitle: button); a.addButton(withTitle: "Cancel"); a.window.initialFirstResponder = t
        if a.runModal() == .alertFirstButtonReturn && !t.stringValue.isEmpty { post("buddy", [key: t.stringValue]) }
    }

    @objc func load() { web.load(URLRequest(url: page)) }

    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        window.makeKeyAndOrderFront(nil)
        return true
    }

    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {  // the bridge is still starting
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { self.load() }
    }

    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler done: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = a.request.url, a.targetFrame?.isMainFrame != false, ["http", "https"].contains(url.scheme ?? "") else { return done(.allow) }
        if a.targetFrame != nil && url.host == page.host && url.port == page.port { return done(.allow) }
        NSWorkspace.shared.open(url)  // links to other sites open in the browser
        done(.cancel)
    }

    func webView(_ w: WKWebView, runJavaScriptAlertPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping () -> Void) {
        let a = NSAlert(); a.messageText = m; a.runModal(); done()
    }

    func webView(_ w: WKWebView, runJavaScriptConfirmPanelWithMessage m: String, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping (Bool) -> Void) {
        let a = NSAlert(); a.messageText = m; a.addButton(withTitle: "OK"); a.addButton(withTitle: "Cancel")
        done(a.runModal() == .alertFirstButtonReturn)
    }

    func webView(_ w: WKWebView, runOpenPanelWith p: WKOpenPanelParameters, initiatedByFrame f: WKFrameInfo, completionHandler done: @escaping ([URL]?) -> Void) {
        let o = NSOpenPanel(); o.allowsMultipleSelection = p.allowsMultipleSelection
        done(o.runModal() == .OK ? o.urls : nil)
    }
}

// deskbuddy --transcribe in.wav out.json ["hint", ...]: speech to text on this Mac, never over the internet; then quits
func transcribe(_ a: [String]) {
    func finish(_ r: [String: String]) {
        try? JSONSerialization.data(withJSONObject: r).write(to: URL(fileURLWithPath: a[1]))
        exit(0)
    }
    SFSpeechRecognizer.requestAuthorization { status in
        guard status == .authorized else { return finish(["error": "Allow Speech Recognition for deskbuddy in System Settings, Privacy & Security"]) }
        let wanted = [Locale.current, Locale(identifier: "en-US")].filter { $0.identifier.hasPrefix("en") }
        guard let r = wanted.lazy.compactMap({ SFSpeechRecognizer(locale: $0) }).first(where: { $0.supportsOnDeviceRecognition }) else { return finish(["error": "No offline speech on this Mac"]) }
        let q = SFSpeechURLRecognitionRequest(url: URL(fileURLWithPath: a[0]))
        q.requiresOnDeviceRecognition = true
        q.shouldReportPartialResults = false
        q.contextualStrings = ["deskbuddy", "hey buddy"] + ((try? JSONSerialization.jsonObject(with: Data((a.count > 2 ? a[2] : "[]").utf8)) as? [String]) ?? [])
        r.recognitionTask(with: q) { result, error in
            if let result = result, result.isFinal { finish(["text": result.bestTranscription.formattedString]) }
            else if error != nil { finish(["text": ""]) }  // nothing said
        }
    }
    DispatchQueue.main.asyncAfter(deadline: .now() + 55) { finish(["error": "too slow"]) }
}

if let i = CommandLine.arguments.firstIndex(of: "--transcribe"), CommandLine.arguments.count > i + 2 {
    NSApplication.shared.setActivationPolicy(.accessory)
    transcribe(Array(CommandLine.arguments[(i + 1)...]))
    NSApplication.shared.run()
}

// deskbuddy --bluetooth "tablet name" port: joins the paired tablet's deskbuddy channel to a local port (laptop/wifi.py); quits when either ends
final class Blue: NSObject, IOBluetoothRFCOMMChannelDelegate {
    let service: [UInt8] = [0x6b, 0x0f, 0x3c, 0x52, 0x8d, 0x1e, 0x4a, 0x57, 0x9c, 0x1b, 0xde, 0x5c, 0xb0, 0xdd, 0x70, 0x01]
    var channel: IOBluetoothRFCOMMChannel?
    let local: NWConnection

    init(port: UInt16) {
        local = NWConnection(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: port)!, using: .tcp)
    }

    func call(_ name: String) {
        let devices = (IOBluetoothDevice.pairedDevices() as? [IOBluetoothDevice]) ?? []
        guard let d = devices.first(where: { $0.name == name }), d.performSDPQuery(self) == kIOReturnSuccess else { exit(2) }
        DispatchQueue.main.asyncAfter(deadline: .now() + 40) { if self.channel?.isOpen() != true { exit(3) } }
    }

    @objc func sdpQueryComplete(_ d: IOBluetoothDevice!, status: IOReturn) {
        var id: BluetoothRFCOMMChannelID = 0
        guard status == kIOReturnSuccess, let r = d.getServiceRecord(for: IOBluetoothSDPUUID(bytes: service, length: 16)),
              r.getRFCOMMChannelID(&id) == kIOReturnSuccess, d.openRFCOMMChannelAsync(&channel, withChannelID: id, delegate: self) == kIOReturnSuccess else { exit(4) }
    }

    func rfcommChannelOpenComplete(_ c: IOBluetoothRFCOMMChannel!, status: IOReturn) {
        guard status == kIOReturnSuccess else { exit(5) }
        channel = c
        local.stateUpdateHandler = { if case .failed = $0 { exit(6) } }
        local.start(queue: .main)
        fromBridge()
    }

    func fromBridge() {
        local.receive(minimumIncompleteLength: 1, maximumLength: 32768) { data, _, end, error in
            if var bytes = data.map({ [UInt8]($0) }), let c = self.channel {
                let mtu = max(1, Int(c.getMTU()))
                bytes.withUnsafeMutableBytes { p in
                    for at in stride(from: 0, to: p.count, by: mtu) {
                        if c.writeSync(p.baseAddress! + at, length: UInt16(min(mtu, p.count - at))) != kIOReturnSuccess { exit(7) }
                    }
                }
            }
            if end || error != nil { self.channel?.close(); exit(0) }
            self.fromBridge()
        }
    }

    func rfcommChannelData(_ c: IOBluetoothRFCOMMChannel!, data: UnsafeMutableRawPointer!, length: Int) {
        local.send(content: Data(bytes: data, count: length), completion: .contentProcessed { if $0 != nil { exit(8) } })
    }

    func rfcommChannelClosed(_ c: IOBluetoothRFCOMMChannel!) { exit(0) }
}

if let i = CommandLine.arguments.firstIndex(of: "--bluetooth"), CommandLine.arguments.count > i + 2, let port = UInt16(CommandLine.arguments[i + 2]) {
    NSApplication.shared.setActivationPolicy(.accessory)
    let blue = Blue(port: port)
    blue.call(CommandLine.arguments[i + 1])
    NSApplication.shared.run()
}

// deskbuddy --listen port rate: what this Mac is playing, as 16-bit mono at that rate, to a local port (laptop/platforms/macos.py,
// for the visualizer). Nothing is recorded or kept; quits when the port closes.
@available(macOS 14.2, *)
final class Ear {
    let local: NWConnection, rate: Double
    var tap = AudioObjectID(0), device = AudioObjectID(0), proc: AudioDeviceIOProcID?
    var sum: Float = 0, count = 0, phase = 0.0, waiting = 0, ready = [Int16]()

    init(port: UInt16, rate: Double) {
        local = NWConnection(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: port)!, using: .tcp)
        self.rate = rate
    }

    func start() {
        local.stateUpdateHandler = { if case .failed = $0 { exit(1) } }
        local.start(queue: .main)
        local.receive(minimumIncompleteLength: 1, maximumLength: 1) { _, _, _, _ in self.stop() }  // the bridge only ever hangs up
        let d = CATapDescription(stereoGlobalTapButExcludeProcesses: [])
        d.isPrivate = true
        d.muteBehavior = .unmuted
        guard AudioHardwareCreateProcessTap(d, &tap) == noErr else { exit(2) }
        var at = AudioObjectPropertyAddress(mSelector: kAudioTapPropertyFormat, mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
        var f = AudioStreamBasicDescription(), size = UInt32(MemoryLayout<AudioStreamBasicDescription>.size)
        guard AudioObjectGetPropertyData(tap, &at, 0, nil, &size, &f) == noErr, f.mSampleRate > 0 else { stop(); return }
        let whole: [String: Any] = [kAudioAggregateDeviceNameKey: "deskbuddy visualizer", kAudioAggregateDeviceUIDKey: UUID().uuidString,
                                    kAudioAggregateDeviceIsPrivateKey: true, kAudioAggregateDeviceTapAutoStartKey: true,
                                    kAudioAggregateDeviceTapListKey: [[kAudioSubTapUIDKey: d.uuid.uuidString, kAudioSubTapDriftCompensationKey: true]]]
        guard AudioHardwareCreateAggregateDevice(whole as CFDictionary, &device) == noErr else { stop(); return }
        let step = rate / f.mSampleRate
        let ok = AudioDeviceCreateIOProcIDWithBlock(&proc, device, .main) { _, input, _, _, _ in
            let buffers = UnsafeMutableAudioBufferListPointer(UnsafeMutablePointer(mutating: input))
            guard let b = buffers.first, let raw = b.mData, self.waiting < 20 else { return }  // 32-bit floats, always, from a tap
            let x = raw.assumingMemoryBound(to: Float.self), ch = max(1, Int(b.mNumberChannels)), n = Int(b.mDataByteSize) / 4 / ch
            for i in 0..<n {
                for c in 0..<ch { self.sum += x[i * ch + c] / Float(ch) }
                self.count += 1; self.phase += step
                if self.phase >= 1 {
                    self.phase -= 1
                    self.ready.append(Int16(max(-1, min(1, self.sum / Float(self.count))) * 32767))
                    self.sum = 0; self.count = 0
                }
            }
            guard self.ready.count >= Int(self.rate) / 25 else { return }  // 25 parcels a second, as many as the bridge looks at
            let out = self.ready
            self.ready.removeAll(keepingCapacity: true)
            self.waiting += 1
            self.local.send(content: out.withUnsafeBytes { Data($0) }, completion: .contentProcessed { e in
                if e != nil { self.stop() }
                self.waiting -= 1
            })
        }
        guard ok == noErr, AudioDeviceStart(device, proc) == noErr else { stop(); return }
        // headphones, HDMI, AirPods: another output can have another rate, so begin again (the bridge calls back in a second)
        var out = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDefaultOutputDevice, mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
        AudioObjectAddPropertyListenerBlock(AudioObjectID(kAudioObjectSystemObject), &out, .main) { _, _ in self.stop() }
    }

    func stop() {
        if let p = proc { AudioDeviceStop(device, p); AudioDeviceDestroyIOProcID(device, p) }
        if device != 0 { AudioHardwareDestroyAggregateDevice(device) }
        if tap != 0 { AudioHardwareDestroyProcessTap(tap) }
        exit(0)
    }
}

if let i = CommandLine.arguments.firstIndex(of: "--listen"), CommandLine.arguments.count > i + 2,
   let port = UInt16(CommandLine.arguments[i + 1]), let rate = Double(CommandLine.arguments[i + 2]) {
    guard #available(macOS 14.2, *) else { exit(9) }
    NSApplication.shared.setActivationPolicy(.accessory)
    let ear = Ear(port: port, rate: rate)
    ear.start()
    NSApplication.shared.run()
}

let delegate = App()
NSApplication.shared.setActivationPolicy(.regular)
NSApplication.shared.delegate = delegate
NSApplication.shared.run()
