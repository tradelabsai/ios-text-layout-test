import XCTest

final class LookTests: XCTestCase {
  func testLook() {
    let board = XCUIApplication(bundleIdentifier: "com.apple.springboard"), app = XCUIApplication()
    app.launch()
    let allow = board.buttons["Allow"]
    if allow.waitForExistence(timeout: 20) { allow.tap() }
    _ = app.staticTexts.containing(NSPredicate(format: "label BEGINSWITH 'allowed'")).firstMatch.waitForExistence(timeout: 40)
    print("LOOK app says: \(app.staticTexts.firstMatch.label)")
    XCUIDevice.shared.press(.home)
    for i in 0..<14 {
      let note = board.otherElements["NotificationShortLookView"].firstMatch
      if note.waitForExistence(timeout: 6) { print("LOOK banner \(i): \(note.label)") }
      sleep(4)
    }
  }
}
