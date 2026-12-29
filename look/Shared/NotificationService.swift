import Intents
import UserNotifications

final class NotificationService: UNNotificationServiceExtension {
  private let lock = NSLock()
  private var handler: ((UNNotificationContent) -> Void)?
  private var plain: UNNotificationContent?
  private var download: URLSessionDownloadTask?

  override func didReceive(_ request: UNNotificationRequest, withContentHandler contentHandler: @escaping (UNNotificationContent) -> Void) {
    let content = request.content
    lock.lock(); handler = contentHandler; plain = content; lock.unlock()
    let data = content.userInfo["body"] as? [String: Any] ?? [:]
    if let from = data["from"] as? [String: Any], let id = from["id"] as? String, let name = from["name"] as? String, !id.isEmpty, !name.isEmpty {
      fetch(from["pic"]) { file, _ in
        guard let file, let face = try? Data(contentsOf: file) else { return self.finish(content) }
        AlertFace.message(content, id: id, name: name, face: face) { self.finish($0 ?? content) }
      }
    } else {
      fetch((data["_richContent"] as? [String: Any])?["image"]) { file, type in
        self.finish(AlertFace.picture(content, file: file, type: type) ?? content)
      }
    }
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

  private func fetch(_ address: Any?, done: @escaping (URL?, String?) -> Void) {
    guard let text = address as? String, let url = URL(string: text), url.scheme == "https" else { return done(nil, nil) }
    let task = URLSession.shared.downloadTask(with: url) { file, answer, _ in
      let good = (answer as? HTTPURLResponse)?.statusCode == 200 && answer?.mimeType?.hasPrefix("image/") == true
      done(good ? file : nil, answer?.mimeType)
    }
    download = task
    task.resume()
  }
}

enum AlertFace {
  static func message(_ content: UNNotificationContent, id: String, name: String, face: Data, done: @escaping (UNNotificationContent?) -> Void) {
    guard let copy = content.mutableCopy() as? UNMutableNotificationContent else { return done(nil) }
    if !copy.title.isEmpty, copy.title != name { copy.body = copy.body.isEmpty ? copy.title : copy.title + "\n" + copy.body }
    let image = INImage(imageData: face)
    let sender = INPerson(personHandle: INPersonHandle(value: id, type: .unknown), nameComponents: nil, displayName: name, image: image,
                          contactIdentifier: nil, customIdentifier: id, isMe: false, suggestionType: .none)
    let intent = INSendMessageIntent(recipients: nil, outgoingMessageType: .outgoingMessageText, content: copy.body, speakableGroupName: nil,
                                     conversationIdentifier: id, serviceName: nil, sender: sender, attachments: nil)
    intent.setImage(image, forParameterNamed: \.sender)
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
