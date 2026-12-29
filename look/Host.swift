import SwiftUI
import UserNotifications

@main struct LookApp: App {
  @State private var words = "asking"
  var body: some Scene {
    WindowGroup { Text(words).task { await start() } }
  }
  func start() async {
    let ok = (try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])) ?? false
    let c = UNMutableNotificationContent()
    c.title = "Dip buyer made a trade"; c.body = "Bought Bitcoin at 98,000 with paper money."
    let face = (try? await URLSession.shared.data(from: URL(string: "https://raw.githubusercontent.com/tradelabsai/ios-text-layout-test/face/look/friend.png")!))?.0 ?? Data()
    AlertFace.message(c, id: "friend", name: "Friend", face: face) { made in
      words = "allowed \(ok), message \(made != nil)"
      print("LOOK allowed \(ok), message \(made != nil), title \(made?.title ?? "none"), subtitle \(made?.subtitle ?? "none")")
      let r = UNNotificationRequest(identifier: "local", content: made ?? c, trigger: UNTimeIntervalNotificationTrigger(timeInterval: 8, repeats: false))
      UNUserNotificationCenter.current().add(r)
    }
  }
}
