"""Run from C:\\TruScan:  python patch_mobile.py
1) clears the typed text when the category/type is changed (Home scan, Simple Mode, Report)
2) adds pull-to-refresh on Home, Reports, Education and Settings (Home/Reports also clear their inputs)
Each step checks its anchor first; a file is only written when every step for it matched.
Safe to run twice (already-patched files are skipped). Undo with: git restore FrontEnd"""
import sys, io
BASE = "FrontEnd/Screens/"
MARK = "/*refresh-patch*/"

def patch(name, steps):
    path = BASE + name
    s = io.open(path, encoding="utf-8", newline="").read()
    if MARK in s:
        print(f"{name}: already patched"); return
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for old, new in steps:
        if s.count(old) != 1:
            print(f"{name}: ANCHOR NOT FOUND ({s.count(old)}x): {old[:60]!r}  -> file left unchanged"); return
        s = s.replace(old, new)
    s = s.replace("\n", nl)
    io.open(path, "w", encoding="utf-8", newline="").write(s)
    print(f"{name}: patched")

RC = "refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={COLORS.muted} colors={[COLORS.muted]} />}"
STATE = "  const [refreshing, setRefreshing] = useState(false);\n"
def refresh_fn(body):
    return ("  " + MARK + "\n  const onRefresh = () => {\n    " + body +
            "\n    setRefreshing(true);\n    setTimeout(() => setRefreshing(false), 600);\n  };\n")

# ---- Home (normal mode)
patch("scanScreen.js", [
 ("TouchableOpacity, ScrollView,\n  StyleSheet, ActivityIndicator, Alert,\n} from 'react-native';",
  "TouchableOpacity, ScrollView, RefreshControl,\n  StyleSheet, ActivityIndicator, Alert,\n} from 'react-native';"),
 ("  const scrollRef = useRef(null);\n",
  "  const scrollRef = useRef(null);\n" + STATE +
  refresh_fn("setInputText(''); setSender(''); setSenderErr(''); setResult(null);")),
 ("  const changeTab = (key) => {\n    setActiveTab(key);\n    setResult(null);\n    setSenderErr('');\n  };",
  "  const changeTab = (key) => {\n    if (key !== activeTab) { setInputText(''); setSender(''); }\n    setActiveTab(key);\n    setResult(null);\n    setSenderErr('');\n  };"),
 ("        ref={scrollRef}\n        contentContainerStyle={styles.content}",
  "        ref={scrollRef}\n        " + RC + "\n        contentContainerStyle={styles.content}"),
])
# ---- Home (Simple Mode)
patch("simpleModeScreen.js", [
 ("TouchableOpacity, ScrollView,\n  StyleSheet, ActivityIndicator, Alert,\n} from 'react-native';",
  "TouchableOpacity, ScrollView, RefreshControl,\n  StyleSheet, ActivityIndicator, Alert,\n} from 'react-native';"),
 ("  const [loading, setLoading]           = useState(false);\n",
  "  const [loading, setLoading]           = useState(false);\n" + STATE),
 ("  const selectType = (type) => {\n    setSelectedType(type);",
  "  const selectType = (type) => {\n    if (type !== selectedType) { setInputText(''); setSender(''); }\n    setSelectedType(type);"),
 ("  // Free Render servers sleep: tell the user why a scan is taking long.\n",
  refresh_fn("setInputText(''); setSender(''); setSenderErr(''); setResult(null);") +
  "  // Free Render servers sleep: tell the user why a scan is taking long.\n"),
 ("<ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps=\"handled\"",
  "<ScrollView " + RC + " contentContainerStyle={styles.content} keyboardShouldPersistTaps=\"handled\""),
])
# ---- Report
patch("reportScreen.js", [
 ("TouchableOpacity, ScrollView,\n  StyleSheet, Modal, FlatList, Animated, ActivityIndicator, Alert,\n} from 'react-native';",
  "TouchableOpacity, ScrollView, RefreshControl,\n  StyleSheet, Modal, FlatList, Animated, ActivityIndicator, Alert,\n} from 'react-native';"),
 ("  useFocusEffect(useCallback(() => () => resetForm(), []));\n",
  "  useFocusEffect(useCallback(() => () => resetForm(), []));\n" + STATE +
  refresh_fn("resetForm();") +
  "  // Changing the report type clears what was typed for the previous type\n"
  "  const changeType = (k) => {\n    if (k !== type) { setText(''); setSender(''); setRemark(''); setErrors({}); }\n    setType(k);\n  };\n"),
 ("          onSelect={setType}", "          onSelect={changeType}"),
 ("      <ScrollView\n        contentContainerStyle={styles.content}\n        keyboardShouldPersistTaps=\"handled\"",
  "      <ScrollView\n        " + RC + "\n        contentContainerStyle={styles.content}\n        keyboardShouldPersistTaps=\"handled\""),
])
# ---- Education
patch("dashboardScreen.js", [
 ("  View, Text, ScrollView, StyleSheet, TouchableOpacity,\n} from 'react-native';",
  "  View, Text, ScrollView, StyleSheet, TouchableOpacity, RefreshControl,\n} from 'react-native';"),
 ("  const [expanded, setExpanded]   = useState(null);\n",
  "  const [expanded, setExpanded]   = useState(null);\n" + STATE + refresh_fn("setExpanded(null);")),
 ("      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>",
  "      <ScrollView " + RC + " contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>"),
])
# ---- Settings
patch("settingScreen.js", [
 ("  Switch, StyleSheet, Modal, FlatList,\n} from 'react-native';",
  "  Switch, StyleSheet, Modal, FlatList, RefreshControl,\n} from 'react-native';"),
 ("  const [showLimits, setShowLimits]     = useState(false);\n",
  "  const [showLimits, setShowLimits]     = useState(false);\n" + STATE +
  refresh_fn("setShowLanguage(false); setShowHelp(false); setShowPrivacy(false); setShowTerms(false); setShowAbout(false); setShowLimits(false);")),
 ("      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>\n",
  "      <ScrollView " + RC + " contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>\n"),
])