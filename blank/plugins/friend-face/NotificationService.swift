import Intents
import UserNotifications

final class NotificationService: UNNotificationServiceExtension {
  private let lock = NSLock()
  private var handler: ((UNNotificationContent) -> Void)?
  private var plain: UNNotificationContent?
  private var download: URLSessionDownloadTask?

  override func didReceive(_ request: UNNotificationRequest, withContentHandler contentHandler: @escaping (UNNotificationContent) -> Void) {
    lock.lock(); handler = contentHandler; plain = request.content; lock.unlock()
    let data = request.content.userInfo["body"] as? [String: Any] ?? [:]
    if data["from"] as? String == "friend" {
      FriendFace.message(request.content) { self.finish($0 ?? request.content) }
      return
    }
    guard let rich = data["_richContent"] as? [String: Any], let text = rich["image"] as? String,
          let address = URL(string: text), address.scheme == "https" else { return finish(request.content) }
    let task = URLSession.shared.downloadTask(with: address) { file, answer, _ in
      self.finish(FriendFace.picture(request.content, file: file, type: answer?.mimeType) ?? request.content)
    }
    download = task
    task.resume()
  }

  override func serviceExtensionTimeWillExpire() {
    download?.cancel()
    lock.lock(); let content = plain; lock.unlock()
    if let content { finish(content) }
  }

  private func finish(_ content: UNNotificationContent) {
    lock.lock(); let answer = handler; handler = nil; lock.unlock()
    answer?(content)
  }
}

enum FriendFace {
  static func message(_ content: UNNotificationContent, done: @escaping (UNNotificationContent?) -> Void) {
    guard let copy = content.mutableCopy() as? UNMutableNotificationContent else { return done(nil) }
    if !copy.title.isEmpty, copy.title != "Friend" { copy.subtitle = copy.title }
    let face = Bundle.main.url(forResource: "friend", withExtension: "png").flatMap { try? Data(contentsOf: $0) }.map { INImage(imageData: $0) }
    let friend = INPerson(personHandle: INPersonHandle(value: "friend", type: .unknown), nameComponents: nil, displayName: "Friend",
                         image: face, contactIdentifier: nil, customIdentifier: "friend", isMe: false, suggestionType: .none)
    let intent = INSendMessageIntent(recipients: nil, outgoingMessageType: .outgoingMessageText, content: copy.body, speakableGroupName: nil,
                                     conversationIdentifier: "friend", serviceName: nil, sender: friend, attachments: nil)
    if let face { intent.setImage(face, forParameterNamed: \.sender) }
    let talk = INInteraction(intent: intent, response: nil)
    talk.direction = .incoming
    talk.donate { _ in done(try? copy.updating(from: intent)) }
  }

  static func picture(_ content: UNNotificationContent, file: URL?, type: String?) -> UNNotificationContent? {
    guard let file, let ending = ["image/png": "png", "image/jpeg": "jpg", "image/gif": "gif"][type ?? ""],
          let copy = content.mutableCopy() as? UNMutableNotificationContent else { return nil }
    let named = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + "." + ending)
    guard (try? FileManager.default.moveItem(at: file, to: named)) != nil,
          let picture = try? UNNotificationAttachment(identifier: "pic", url: named) else { return nil }
    copy.attachments = [picture]
    return copy
  }
}
