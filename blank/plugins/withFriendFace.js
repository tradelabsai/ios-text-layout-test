const { withXcodeProject, withDangerousMod, withInfoPlist, withEntitlementsPlist } = require('expo/config-plugins');
const fs = require('fs'), path = require('path');
const NAME = 'FriendFace', FROM = path.join(__dirname, 'friend-face'), SWIFT = 'NotificationService.swift', FACE = 'friend.png', MESSAGE = 'INSendMessageIntent';
const EMBED = 'Embed Foundation Extensions';
const help = n => require(path.join(path.dirname(require.resolve('expo-widgets/package.json')), 'plugin/build/ios/xcode', n))[n];

const INFO = `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleDisplayName</key><string>Face Test</string>
  <key>CFBundleExecutable</key><string>$(EXECUTABLE_NAME)</string>
  <key>CFBundleIdentifier</key><string>$(PRODUCT_BUNDLE_IDENTIFIER)</string>
  <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
  <key>CFBundleName</key><string>$(PRODUCT_NAME)</string>
  <key>CFBundlePackageType</key><string>$(PRODUCT_BUNDLE_PACKAGE_TYPE)</string>
  <key>CFBundleShortVersionString</key><string>$(MARKETING_VERSION)</string>
  <key>CFBundleVersion</key><string>$(CURRENT_PROJECT_VERSION)</string>
  <key>NSExtension</key>
  <dict>
    <key>NSExtensionPointIdentifier</key><string>com.apple.usernotifications.service</string>
    <key>NSExtensionPrincipalClass</key><string>$(PRODUCT_MODULE_NAME).NotificationService</string>
  </dict>
</dict>
</plist>
`;
const RIGHTS = `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict/></plist>
`;

module.exports = function withFriendFace(config) {
  const bundleIdentifier = config.ios.bundleIdentifier + '.face';
  const ios = ((((config.extra ??= {}).eas ??= {}).build ??= {}).experimental ??= {}).ios ??= {};
  ios.appExtensions = [...(ios.appExtensions ?? []).filter(x => x.targetName !== NAME), { targetName: NAME, bundleIdentifier, entitlements: {} }];

  config = withEntitlementsPlist(config, c => { c.modResults['com.apple.developer.usernotifications.communication'] = true; return c; });
  config = withInfoPlist(config, c => { c.modResults.NSUserActivityTypes = [...new Set([...(c.modResults.NSUserActivityTypes ?? []), MESSAGE])]; return c; });
  config = withDangerousMod(config, ['ios', c => {
    const to = path.join(c.modRequest.platformProjectRoot, NAME);
    fs.mkdirSync(to, { recursive: true });
    for (const f of [SWIFT, FACE]) fs.copyFileSync(path.join(FROM, f), path.join(to, f));
    fs.writeFileSync(path.join(to, 'Info.plist'), INFO);
    fs.writeFileSync(path.join(to, NAME + '.entitlements'), RIGHTS);
    return c;
  }]);
  return withXcodeProject(config, c => {
    const p = c.modResults;
    if (p.pbxTargetByName(NAME)) return c;
    const list = help('addXCConfigurationList')(p, {
      targetName: NAME, bundleIdentifier, deploymentTarget: c.ios?.deploymentTarget ?? '16.4', appleTeamId: c.ios?.appleTeamId,
      marketingVersion: c.ios?.version ?? c.version ?? '1.0', currentProjectVersion: c.ios?.buildNumber ?? '1',
    });
    const productFile = help('addProductFile')(p, { targetName: NAME, groupName: EMBED });
    const target = help('addToPbxNativeTargetSection')(p, { targetName: NAME, targetUuid: p.generateUuid(), productFile, xCConfigurationList: list });
    help('addToPbxProjectSection')(p, target);
    help('addTargetDependency')(p, target);
    help('addBuildPhases')(p, { targetUuid: target.uuid, groupName: EMBED, productFile, widgetFiles: [SWIFT], resourceFileRefs: [] });
    p.addBuildPhase([FACE], 'PBXResourcesBuildPhase', 'Resources', target.uuid, 'app_extension', '""');
    help('addPbxGroup')(p, { targetName: NAME, widgetFiles: [SWIFT, FACE, 'Info.plist'] });
    return c;
  });
};
