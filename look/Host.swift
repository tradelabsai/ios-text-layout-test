import SwiftUI
import UserNotifications

// Runs the extension's own code (didReceive) on three kinds of alerts, then shows what came out, again and again.
@main struct LookApp: App {
  @State private var words = "asking"
  @State private var services: [NotificationService] = []
  var body: some Scene {
    WindowGroup { Text(words).task { await start() } }
  }
  func start() async {
    let ok = (try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])) ?? false
    let u = "https://raw.githubusercontent.com/tradelabsai/ios-text-layout-test/face/look/friend.png"
    let kinds: [(String, String, [String: Any])] = [
      ("Your lesson is waiting", "Two minutes and it is done.", ["from": ["id": "friend", "name": "Friend", "pic": u]]),
      ("Above 98,000", "The alert you set went off.", ["_richContent": ["image": u]]),
      ("No picture there", "A message whose picture is missing stays as it came.", ["from": ["id": "friend", "name": "Friend", "pic": u + ".missing"]])]
    var said = "allowed \(ok)"
    for (n, k) in kinds.enumerated() {
      let c = UNMutableNotificationContent(); c.title = k.0; c.body = k.1; c.userInfo = ["body": k.2]
      let s = NotificationService(); services.append(s)
      let made: UNNotificationContent = await withCheckedContinuation { go in
        s.didReceive(UNNotificationRequest(identifier: "in\(n)", content: c, trigger: nil)) { go.resume(returning: $0) }
      }
      said += " | \(n): \(made.title) / \(made.subtitle) / pictures \(made.attachments.count)"
      for turn in 0..<(n == 2 ? 1 : 4) {
        if n == 1 && turn > 1 { break }
        let at = n == 2 ? 90.0 : Double(12 + turn * 26 + n * 13)
        try? await UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: "\(n)-\(turn)", content: made, trigger: UNTimeIntervalNotificationTrigger(timeInterval: at, repeats: false)))
      }
    }
    words = "allowed: " + said
  }
}
