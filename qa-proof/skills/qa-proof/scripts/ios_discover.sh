#!/bin/bash
# Detect an iOS project's build setup and capabilities for the qa-proof settings file: ios_discover.sh [--devices]
ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd); cd "$ROOT" || exit 1
if [ -z "${DEVELOPER_DIR:-}" ] && xcode-select -p 2>/dev/null | grep -q CommandLineTools; then
  X=$(ls -d /Applications/Xcode*.app 2>/dev/null | sort | tail -1); [ -n "$X" ] && export DEVELOPER_DIR="$X/Contents/Developer"; fi
echo "developer_dir: ${DEVELOPER_DIR:-$(xcode-select -p)}"
xcodebuild -version 2>/dev/null | head -1
ff() { local d=$1; shift; find . -maxdepth "$d" \( -name Pods -o -name Carthage -o -name .build -o -path ./.claude -o -name node_modules -o -name DerivedData -o -name '*.xcodeproj' -o -name '*.xcworkspace' \) -prune -o \( "$@" \) -print 2>/dev/null; }
fb() { local d=$1; shift; find . -maxdepth "$d" \( -name Pods -o -name .build -o -path ./.claude -o -name node_modules \) -prune -o \( "$@" \) -print 2>/dev/null; }
WS=$(fb 3 -name '*.xcworkspace' -not -path '*.xcodeproj/*' | head -3)
PJ=$(fb 3 -name '*.xcodeproj' | head -3)
echo "workspace: ${WS:-none}"; echo "project: ${PJ:-none}"
for f in Package.swift Podfile Cartfile project.yml Project.swift Tuist; do [ -e "$f" ] && echo "tooling: $f"; done
C=$(echo "$WS" | head -1); FLAG=-workspace; [ -z "$C" ] && C=$(echo "$PJ" | head -1) && FLAG=-project
if [ -n "$C" ]; then
  J=$(mktemp); xcodebuild $FLAG "$C" -list -json -disableAutomaticPackageResolution 2>/dev/null > "$J"
  /usr/bin/python3 -I - "$J" <<'PY'
import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: print("schemes: (xcodebuild -list failed; see app_schemes)"); sys.exit()
k=d.get("workspace") or d.get("project") or {}
print("schemes:", ", ".join(k.get("schemes",[])))
t=k.get("targets",[])
if t: print("targets:", ", ".join(t))
PY
  rm -f "$J"
fi
echo "app_schemes: $(fb 6 -name '*.xcscheme' -path '*xcshareddata*' | sed -E 's|.*/||;s|\.xcscheme$||' | sort -u | tr '\n' ' ')"
PBX=$(echo "$PJ" | head -1)/project.pbxproj
if [ -f "$PBX" ]; then
  echo "deployment_targets: $(grep -oE 'IPHONEOS_DEPLOYMENT_TARGET = [0-9.]+' "$PBX" | awk '{print $3}' | sort -u | tr '\n' ' ')"
  echo "unit_test_bundles: $(grep -c 'product-type.bundle.unit-test' "$PBX")  ui_test_bundles: $(grep -c 'product-type.bundle.ui-testing' "$PBX")  extensions: $(grep -cE 'product-type.app-extension|extensionkit' "$PBX")"
  grep -q SWIFT_STRICT_CONCURRENCY "$PBX" && echo "strict_concurrency: $(grep -oE 'SWIFT_STRICT_CONCURRENCY = [a-z]+' "$PBX" | sort -u | awk '{print $3}' | tr '\n' ' ')"
fi
echo "test_plans: $(fb 5 -name '*.xctestplan' | wc -l | tr -d ' ')  storekit_configs: $(fb 5 -name '*.storekit' | wc -l | tr -d ' ')"
SRC=$(ff 99 -name '*.swift' -o -name '*.m' -o -name '*.mm')
echo "source_files: $(echo "$SRC" | grep -c .)  swiftui_files: $(echo "$SRC" | tr '\n' '\0' | xargs -0 grep -l 'import SwiftUI' 2>/dev/null | wc -l | tr -d ' ')"
PL=$({ ff 99 -name 'Info.plist' -o -name '*.entitlements'; fb 4 -name project.pbxproj; })
echo "usage_descriptions: $(echo "$PL" | tr '\n' '\0' | xargs -0 grep -ohE 'NS[A-Za-z]+UsageDescription' 2>/dev/null | sort -u | sed 's/UsageDescription//' | tr '\n' ' ')"
echo "background_modes: $(echo "$PL" | tr '\n' '\0' | xargs -0 grep -ohE '<string>(audio|location|voip|fetch|processing|remote-notification|bluetooth-[a-z]+|external-accessory)</string>' 2>/dev/null | sed -E 's/<\/?string>//g' | sort -u | tr '\n' ' ')"
echo "entitlements: $(echo "$PL" | grep entitlements | tr '\n' '\0' | xargs -0 grep -ohE '<key>com\.apple\.[a-z.-]+</key>' 2>/dev/null | sed -E 's/<\/?key>//g;s/com\.apple\.(developer\.)?//' | sort -u | tr '\n' ' ')"
IMP=$(echo "$SRC" | tr '\n' '\0' | xargs -0 grep -ohE '^(@?import|#import <)[ ]*[A-Za-z_]+' 2>/dev/null | sed -E 's/.*[ <]//' | sort | uniq -c | sort -rn)
echo "top_imports: $(echo "$IMP" | head -40 | awk '{printf "%s(%s) ", $2, $1}')"
has() { echo "$IMP" | awk '{print $2}' | grep -qxE "$1"; }
code() { echo "$SRC" | tr '\n' '\0' | xargs -0 grep -lE "$1" 2>/dev/null | head -1 | grep -q .; }
P="core"
has 'CoreImage|Metal|MetalKit|MetalPetal|Photos|PhotosUI' && P="$P photo-editing"
has 'AVFoundation|AVKit|VideoToolbox' && code 'AVMutableComposition|AVAssetExportSession|AVAssetWriter' && P="$P video-editing"
code 'AVCaptureSession|AVCaptureMovieFileOutput|AVCaptureVideoDataOutput' && P="$P camera"
{ has 'AVFAudio|AudioToolbox|AudioKit' || code 'AVAudioEngine|AVAudioPlayer'; } && P="$P audio"
has 'ReplayKit' && P="$P screen-recording"
has 'NetworkExtension' && P="$P vpn-network"
has 'StoreKit|RevenueCat|Adapty|Qonversion' && P="$P purchases"
has 'GoogleMobileAds|AppTrackingTransparency|AdSupport|AppsFlyerLib|FBSDKCoreKit|FBAudienceNetwork' && P="$P ads-tracking"
has 'UserNotifications' && P="$P notifications"
has 'HealthKit' && P="$P health"
has 'WidgetKit|ActivityKit' && P="$P widgets-live"
has 'CoreData|SwiftData|CloudKit|GRDB|RealmSwift' && P="$P data-sync"
{ has 'PDFKit|QuickLook' || code 'UIGraphicsPDFRenderer|UIPrintInteractionController'; } && P="$P documents-pdf"
{ has 'VisionKit' || code 'VNDocumentCameraViewController|VNRecognizeTextRequest'; } && P="$P scanner-pdf"
code '[Tt]ele[Pp]rompt|[Pp]rompter|wordsPerMinute|[Ss]criptScroll' && P="$P teleprompter"
has 'CoreLocation|MapKit' && P="$P location"
has 'CoreML|Vision|NaturalLanguage|Speech' && P="$P on-device-ml"
code 'URLSession|Alamofire' && P="$P networking"
has 'AuthenticationServices|LocalAuthentication|FirebaseAuth|GoogleSignIn' && P="$P auth-security"
has 'AppIntents|Intents' && P="$P intents-shortcuts"
code 'BGTaskScheduler|beginBackgroundTask' && P="$P background-work"
[ -f "$PBX" ] && grep -q 'product-type.app-extension' "$PBX" && P="$P extensions"
echo "capability_packs: $P"
if [ "${1:-}" = "--devices" ]; then
  echo "simulators: $(xcrun simctl list devices available 2>/dev/null | grep -E 'iPhone|iPad' | sed -E 's/^ +//;s/ \(.*//' | sort -u | head -8 | tr '\n' ',')"
  echo "physical: $(xcrun devicectl list devices 2>/dev/null | awk -F'  +' 'NR>2{print $1" "$2}' | head -6 | tr '\n' ',')"
fi
