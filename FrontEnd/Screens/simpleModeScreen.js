//// TruScan/FrontEnd/Screens/simpleModeScreen.js
// Simple Mode home screen — big colorful Message/Email/Link scan buttons,
// purple theme. Rendered as the "Home" tab whenever Simple Mode is on.
import React, { useState, useMemo, useEffect } from 'react';
import {
  View, Text, TextInput, TouchableOpacity, ScrollView, RefreshControl,
  StyleSheet, ActivityIndicator, Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useApp }          from '../Context/AppContext';
import { analyzeText }     from '../Service/analyzeService';
import { getScanned, rememberScan } from '../Service/scanCache';
import { useLang } from '../Service/i18n';
import { validateInput, validateSender, scanErrorKey, isFlagged, isOutside, goToReport, goToEducation } from '../Service/ScanHelpers';
import SuspiciousCard   from '../Components/SuspiciousCard';
import PasteboardBanner from '../Components/PasteboardBanner';
import { usePasteboardSuggestion } from '../Service/pasteboard';
import { maybeShowScanAlert }      from '../Service/scanFeedback';
import { getTheme, SIMPLE_SCAN_BUTTONS, RADIUS, SPACING, SHADOW, getRiskColors } from '../Service/theme';
const SCAN_TYPES = ['message', 'email', 'link'];
// ─── BIG RESULT BANNER ────────────────────────────────────────────────────────
function BigResultBanner({ result, styles, COLORS }) {
  const { t: tr } = useLang();
  if (!result) return null;
  const risk = getRiskColors(result.prediction, COLORS);
  const rows = {
    scam:       ['⚠️', 'simple.scamHead',       'simple.scamDetail'],
    phishing:   ['⚠️', 'simple.phishingHead',   'simple.scamDetail'],
    smishing:   ['⚠️', 'simple.smishingHead',   'simple.scamDetail'],
    suspicious: ['⚡', 'simple.suspiciousHead', 'simple.suspiciousDetail'],
    safe:       ['✅', 'simple.safeHead',       'simple.safeDetail'],
    out_of_scope: ['🧭', 'simple.outsideHead',  'simple.outsideDetail'],
  };
  const row = rows[result.prediction] || ['❓', 'simple.unsureHead', 'simple.unsureDetail'];
  const config = { emoji: row[0], headline: tr(row[1]), detail: tr(row[2]) };
  return (
    <View style={[styles.bigBanner, { backgroundColor: risk.bg, borderColor: risk.border }]}>
      <Text style={styles.bigEmoji}>{config.emoji}</Text>
      <Text style={[styles.bigHeadline, { color: risk.text }]}>{config.headline}</Text>
      <Text style={[styles.bigDetail, { color: risk.text }]}>{config.detail}</Text>
      {!isOutside(result) && (
        <View style={styles.confRow}>
          <Text style={[styles.confLabel, { color: risk.text }]}>{tr('simple.confidence')}</Text>
          <Text style={[styles.confValue, { color: risk.text }]}>{result.confidence}%</Text>
        </View>
      )}
    </View>
  );
}
// ─── WHY CARD: the reasons behind the result, in big plain text ──────────────
const SRC_ICON = { verified: '✅', verified_link: '✅', spoofed: '🚫', mismatch: '⚠️', unverified: '❔' };
const SRC_KEY  = {
  verified: 'src.verified', verified_link: 'src.verified_link', spoofed: 'src.spoofed',
  mismatch: 'src.mismatch', unverified: 'src.unverified',
};
function WhyCard({ result, styles, COLORS, BIG }) {
  const { t: tr, ind, copyLang } = useLang();
  if (!result) return null;
  if (isOutside(result)) {
    return (
      <View style={styles.whyCard}>
        <Text style={[styles.whyTitle, { fontSize: BIG.base }]}>{tr('res.outsideWhy')}</Text>
        <Text style={[styles.whyText, { fontSize: BIG.sm, marginBottom: SPACING.sm }]}>{tr('res.outsideBody')}</Text>
        <Text style={[styles.whySub, { fontSize: BIG.xs }]}>{tr('res.outsideList')}</Text>
        {(result.scope?.supported || []).map((c) => (
          <View key={c.id} style={styles.whyRow}>
            <View style={[styles.whyDot, { backgroundColor: COLORS.safe }]} />
            <Text style={[styles.whyText, { fontSize: BIG.sm }]}>{tr('cat.' + c.id) || c.label}</Text>
          </View>
        ))}
        <Text style={[styles.whyText, { fontSize: BIG.xs, marginTop: 4 }]}>{tr('res.channelNote')}</Text>
      </View>
    );
  }
  const kind = ['scam', 'suspicious'].includes(result.prediction) ? result.prediction : 'safe';
  const isScam = kind !== 'safe';
  const dot = (c) => ({ red: COLORS.scam, amber: COLORS.suspicious, green: COLORS.safe }[c]);
  const sc = result.source_check;
  const feats = result.indicators?.top_features || [];
  const explainKey = kind === 'scam' ? 'res.explainScam' : kind === 'suspicious' ? 'res.explainSuspicious' : 'res.explainSafe';
  const Row = ({ text, color }) => (
    <View style={styles.whyRow}>
      <View style={[styles.whyDot, { backgroundColor: dot(color) }]} />
      <Text style={[styles.whyText, { fontSize: BIG.sm }]}>{text}</Text>
    </View>
  );
  return (
    <View style={styles.whyCard}>
      <Text style={[styles.whyTitle, { fontSize: BIG.base }]}>
        {tr(kind === 'scam' ? 'res.whyScam' : kind === 'suspicious' ? 'res.whySuspicious' : 'res.whySafe')}
      </Text>
      <Text style={[styles.whyText, { fontSize: BIG.sm, marginBottom: SPACING.sm }]}>
        {tr(explainKey, { n: result.risk_score ?? result.confidence })}
      </Text>
      {result.scope?.limited && (
        <Text style={[styles.whyText, { fontSize: BIG.xs, marginBottom: SPACING.sm }]}>⚠️ {tr('res.limited')}</Text>
      )}
      <Text style={[styles.whySub, { fontSize: BIG.xs }]}>{tr('res.indicators')}</Text>
      {feats.length > 0
        ? feats.map((label, i) => <Row key={`f${i}`} text={ind(label)} color={isScam ? 'red' : 'green'} />)
        : <Row text={isScam ? tr('res.noIndScam') : tr('res.noIndSafe')} color={isScam ? 'red' : 'green'} />}
      {sc && (
        <>
          <Text style={[styles.whySub, { fontSize: BIG.xs, marginTop: SPACING.md }]}>{tr('src.title')}</Text>
          {SRC_KEY[sc.status]
            ? <Text style={[styles.whyText, { fontSize: BIG.sm, fontWeight: '800' }]}>
                {SRC_ICON[sc.status]} {tr(SRC_KEY[sc.status])}{sc.entity ? ` · ${sc.entity}` : ''}
              </Text>
            : <Text style={[styles.whyText, { fontSize: BIG.sm }]}>{tr('src.none')}</Text>}
          {(sc.indicators || []).map((it, i) => (
            <Row key={`s${i}`} text={copyLang === 'fil' ? it.fil : it.en}
                 color={it.severity === 'high' ? 'red' : it.severity === 'info' ? 'green' : 'amber'} />
          ))}
          {result.adjustment && result.adjustment !== 'none' && (
            <Text style={[styles.whyText, { fontSize: BIG.xs, marginTop: 4 }]}>
              {tr(result.adjustment === 'raised' ? 'src.raised' : 'src.lowered', { n: result.model_score })}
            </Text>
          )}
          {!!(copyLang === 'fil' ? sc.caution_fil : sc.caution_en) && (
            <Text style={[styles.whyText, { fontSize: BIG.xs, marginTop: SPACING.sm, fontStyle: 'italic' }]}>
              {copyLang === 'fil' ? sc.caution_fil : sc.caution_en}
            </Text>
          )}
        </>
      )}
    </View>
  );
}
// ─── MAIN SCREEN ──────────────────────────────────────────────────────────────
export default function SimpleModeScreen({ navigation }) {
  const [selectedType, setSelectedType] = useState(null);
  const [inputText, setInputText]       = useState('');
  const [sender, setSender]             = useState('');
  const [senderErr, setSenderErr]       = useState('');   // i18n key of the sender error, '' = none
  const [slow, setSlow]                 = useState(false);
  const [result, setResult]             = useState(null);
  const [loading, setLoading]           = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  // Theme: follows Light Mode even while Simple Mode is on
  const { lightMode, scanAlerts, autoScanPasteboard } = useApp();
  const { t: tr, copyLang } = useLang();
  const COLORS        = getTheme(true, lightMode);
  const SIMPLE_COLORS = COLORS;
  const styles        = useMemo(() => makeStyles(SIMPLE_COLORS), [lightMode]);
  const BIG = { xs: 15, sm: 18, base: 20, md: 23, lg: 28, xl: 34, xxl: 40 };
  const selectType = (type) => {
    if (type !== selectedType) { setInputText(''); setSender(''); }
    setSelectedType(type);
    setSenderErr('');
    setResult(null);
  };
  /*refresh-patch*/
  const onRefresh = () => {
    setInputText(''); setSender(''); setSenderErr(''); setResult(null);
    setRefreshing(true);
    setTimeout(() => setRefreshing(false), 600);
  };
  // Free Render servers sleep: tell the user why a scan is taking long.
  useEffect(() => {
    if (!loading) { setSlow(false); return undefined; }
    const id = setTimeout(() => setSlow(true), 8000);
    return () => clearTimeout(id);
  }, [loading]);
  // Editing the input makes the old result stale
  const onChangeInput = (txt) => {
    setInputText(txt);
    if (result) setResult(null);
  };
  const { suggestion, dismiss, accept } = usePasteboardSuggestion(autoScanPasteboard, inputText);

  const onChangeSender = (txt) => {
    setSender(txt);
    setSenderErr('');
    if (result) setResult(null);
  };

  const handleScan = async (textArg, typeArg) => {
    const text = typeof textArg === 'string' ? textArg : inputText;
    const type = typeof typeArg === 'string' ? typeArg : selectedType;
    const from = type === 'link' ? '' : sender.trim();
    const check = validateInput(type, text);
    if (!check.ok) {
      Alert.alert(tr('scan.cannot'), check[copyLang], [{ text: tr('alert.ok') }]);
      return;
    }
    // The origin must be typed for messages and e-mails; an e-mail needs a valid address
    if (type !== 'link') {
      const sv = validateSender(type, from);
      if (!sv.ok) {
        setSenderErr(sv.key);
        return;
      }
    }
    setSenderErr('');
    const cached = getScanned(text, from);
    if (cached) {
      setResult(cached);
      Alert.alert(tr('scan.alreadyTitle'), tr('scan.alreadyBody'));
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      const data = await analyzeText(text, from);
      rememberScan(text, data, from);
      setResult(data);
      maybeShowScanAlert({
        enabled: scanAlerts, result: data, lang: copyLang,
        onReport: () => goToReport(navigation, { text: text.trim(), tab: type, result: data, sender: from }),
        onLearn:  () => goToEducation(navigation, 'types'),
      });
    } catch (e) {
      Alert.alert(tr('scan.errorTitle'), tr(scanErrorKey(e)));
    } finally {
      setLoading(false);
    }
  };
  const scanSuggestion = () => {
    const sug = accept();
    if (!sug) return;
    setSelectedType(sug.tab);
    setInputText(sug.text);
    setSender('');
    setSenderErr('scan.senderErr');   // ask for the origin before scanning
  };

  const scanAnother = () => { setInputText(''); setSender(''); setSenderErr(''); setResult(null); };
  const reportIt = () => goToReport(navigation, { text: inputText.trim(), tab: selectedType, result, sender: selectedType === 'link' ? '' : sender.trim() });
  const flagged = isFlagged(result);
  const outside = isOutside(result);
  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <ScrollView refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={COLORS.muted} colors={[COLORS.muted]} />} contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled" showsVerticalScrollIndicator={false}>
        <PasteboardBanner
          suggestion={suggestion} COLORS={COLORS} fs={BIG} lang={copyLang}
          onScan={scanSuggestion} onDismiss={dismiss}
        />
        {/* Brand */}
        <View style={styles.brandRow}>
          <View style={styles.brandBadge}>
            <Text style={styles.brandBadgeIcon}>🛡️</Text>
          </View>
          <Text style={[styles.brand, { fontSize: BIG.lg }]}>TRUSCAN</Text>
        </View>
        <Text style={[styles.simpleLabel, { fontSize: BIG.md }]}>{tr('simple.label')}</Text>
        {/* Three big scan buttons */}
        <View style={[styles.btnStack, !selectedType && styles.btnStackFill]}>
          {SCAN_TYPES.map(type => {
            const cfg = SIMPLE_SCAN_BUTTONS[type];
            const active = selectedType === type;
            return (
              <TouchableOpacity
                key={type}
                style={[styles.scanTypeBtn, !selectedType && styles.scanTypeBtnTall, { backgroundColor: cfg.bg }, active && styles.scanTypeBtnActive]}
                onPress={() => selectType(type)}
                activeOpacity={0.85}
              >
                <Text style={[styles.scanTypeIcon, !selectedType && { fontSize: 32 }]}>{cfg.icon}</Text>
                <Text style={[styles.scanTypeLabel, { fontSize: selectedType ? BIG.base : BIG.md }]}>{tr('simple.' + type)}</Text>
              </TouchableOpacity>
            );
          })}
        </View>
        {/* Input + Scan — revealed once a type is picked */}
        {selectedType ? (
          <>
            <TextInput
              style={[styles.textInput, { fontSize: BIG.base }]}
              multiline
              placeholder={tr('simple.placeholder')}
              placeholderTextColor={SIMPLE_COLORS.hint}
              value={inputText}
              onChangeText={onChangeInput}
              textAlignVertical="top"
            />
            {selectedType !== 'link' && (
              <View style={styles.senderWrap}>
                <Text style={[styles.senderLabel, { fontSize: BIG.sm }]}>{tr('scan.sender')}</Text>
                <TextInput
                  style={[styles.senderInput, { fontSize: BIG.base }]}
                  maxLength={254}
                  autoCapitalize="none"
                  autoCorrect={false}
                  keyboardType={selectedType === 'email' ? 'email-address' : 'default'}
                  placeholder={tr(selectedType === 'email' ? 'ph.senderEmail' : 'ph.sender')}
                  placeholderTextColor={SIMPLE_COLORS.hint}
                  value={sender}
                  onChangeText={onChangeSender}
                />
                {!!senderErr && <Text style={[styles.senderErr, { fontSize: BIG.sm }]}>{tr(senderErr)}</Text>}
              </View>
            )}
            <BigResultBanner result={result} styles={styles} COLORS={COLORS} />
            <WhyCard result={result} styles={styles} COLORS={COLORS} BIG={BIG} />
            <TouchableOpacity
              style={[styles.bigScanBtn, loading && styles.bigScanBtnDisabled]}
              onPress={result ? scanAnother : () => handleScan()}
              disabled={loading}
              activeOpacity={0.85}
            >
              {loading
                ? <ActivityIndicator color="#FFF" size="large" />
                : <Text style={[styles.bigScanBtnText, { fontSize: BIG.md }]}>{result ? tr('simple.another') : tr('simple.scan')}</Text>
              }
            </TouchableOpacity>
            {loading && slow && (
              <Text style={[styles.slowHint, { fontSize: BIG.xs }]}>{tr('scan.slow')}</Text>
            )}
            {flagged && (
              <SuspiciousCard
                COLORS={COLORS}
                fs={BIG}
                lang={copyLang}
                onReport={reportIt}
                onLearn={() => goToEducation(navigation, 'types')}
              />
            )}
            {outside && (
              <SuspiciousCard
                outside
                COLORS={COLORS}
                fs={BIG}
                lang={copyLang}
                onReport={reportIt}
                onLearn={() => goToEducation(navigation, 'types')}
              />
            )}
            {result && !flagged && !outside && (
              <TouchableOpacity style={styles.reportBtn} onPress={reportIt} activeOpacity={0.85}>
                <Text style={[styles.reportBtnText, { fontSize: BIG.sm }]}>{tr('simple.wrong')}</Text>
              </TouchableOpacity>
            )}
          </>
        ) : (
          /* Instruction hero — shown before a scan type is picked */
          <View style={styles.hero}>
            <Text style={styles.heroWarnIcon}>⚠️</Text>
            <Text style={[styles.heroText, { fontSize: BIG.sm }]}>
              {tr('simple.hero')}
            </Text>
            <Text style={styles.heroCheckIcon}>✔️</Text>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
// ─── STYLES ───────────────────────────────────────────────────────────────────
const makeStyles = (SIMPLE_COLORS) => StyleSheet.create({
  safe:    { flex: 1, backgroundColor: SIMPLE_COLORS.background },
  content: { flexGrow: 1, padding: SPACING.lg, paddingBottom: SPACING.xl },
  brandRow: { flexDirection: 'row', alignItems: 'center', gap: SPACING.sm, marginBottom: 4 },
  brandBadge: {
    width: 34, height: 34, borderRadius: 10, backgroundColor: SIMPLE_COLORS.navCard,
    alignItems: 'center', justifyContent: 'center',
  },
  brandBadgeIcon: { fontSize: 16 },
  brand:       { color: SIMPLE_COLORS.ink, fontWeight: '800', letterSpacing: 1 },
  simpleLabel: { color: SIMPLE_COLORS.accentGreen, fontWeight: '800', marginBottom: SPACING.lg, letterSpacing: 0.5 },
  btnStack: { gap: SPACING.sm, marginBottom: SPACING.lg },
  btnStackFill: { flex: 3, gap: SPACING.md },
  scanTypeBtnTall: { flex: 1, minHeight: 84 },
  scanTypeBtn: {
    flexDirection: 'row', alignItems: 'center', gap: SPACING.sm,
    borderRadius: RADIUS.lg, paddingVertical: SPACING.md, paddingHorizontal: SPACING.lg,
    ...SHADOW.card,
  },
  scanTypeBtnActive: { borderWidth: 2, borderColor: SIMPLE_COLORS.ink },
  scanTypeIcon:  { fontSize: 20 },
  scanTypeLabel: { color: '#FFFFFF', fontWeight: '800', letterSpacing: 0.5 },
  hero: {
    borderRadius: RADIUS.lg, backgroundColor: SIMPLE_COLORS.surface,
    borderWidth: 1.5, borderColor: SIMPLE_COLORS.border,
    padding: SPACING.xl, alignItems: 'center', justifyContent: 'center', marginTop: SPACING.sm,
    flex: 2, minHeight: 170,
  },
  heroWarnIcon:  { fontSize: 44, marginBottom: SPACING.sm },
  heroCheckIcon: { fontSize: 24, marginTop: SPACING.sm },
  heroText:      { color: SIMPLE_COLORS.ink, fontWeight: '600', textAlign: 'center', lineHeight: 24 },
  textInput: {
    backgroundColor: SIMPLE_COLORS.surface, borderWidth: 2, borderColor: SIMPLE_COLORS.border2,
    borderRadius: RADIUS.lg, padding: SPACING.lg, minHeight: 140, flexGrow: 1,
    color: SIMPLE_COLORS.ink, lineHeight: 30, marginBottom: SPACING.md, ...SHADOW.card,
  },
  senderWrap:  { marginBottom: SPACING.md },
  senderLabel: { color: SIMPLE_COLORS.muted, fontWeight: '800', marginBottom: 6 },
  senderInput: {
    backgroundColor: SIMPLE_COLORS.surface, borderWidth: 2, borderColor: SIMPLE_COLORS.border2,
    borderRadius: RADIUS.lg, paddingHorizontal: SPACING.lg, paddingVertical: 14, color: SIMPLE_COLORS.ink,
  },
  senderErr:   { color: SIMPLE_COLORS.scam, fontWeight: '700', marginTop: 6 },
  slowHint:    { color: SIMPLE_COLORS.muted, textAlign: 'center', marginBottom: SPACING.md, lineHeight: 22 },
  whyCard: {
    backgroundColor: SIMPLE_COLORS.surface, borderWidth: 2, borderColor: SIMPLE_COLORS.border2,
    borderRadius: RADIUS.lg, padding: SPACING.lg, marginBottom: SPACING.md, ...SHADOW.card,
  },
  whyTitle: { color: SIMPLE_COLORS.ink, fontWeight: '800', marginBottom: SPACING.sm },
  whySub:   { color: SIMPLE_COLORS.muted, fontWeight: '800', letterSpacing: 0.5, textTransform: 'uppercase', marginBottom: 6 },
  whyRow:   { flexDirection: 'row', alignItems: 'flex-start', gap: 10, marginBottom: 6 },
  whyDot:   { width: 10, height: 10, borderRadius: 5, marginTop: 7 },
  whyText:  { color: SIMPLE_COLORS.ink, flex: 1, lineHeight: 26 },
  bigScanBtn: {
    backgroundColor: SIMPLE_COLORS.primary, borderRadius: RADIUS.lg,
    paddingVertical: SPACING.lg, alignItems: 'center', justifyContent: 'center',
    marginBottom: SPACING.sm, ...SHADOW.card,
  },
  bigScanBtnDisabled: { backgroundColor: SIMPLE_COLORS.border2 },
  bigScanBtnText:     { color: '#FFFFFF', fontWeight: '900', letterSpacing: 0.5 },
  reportBtn: {
    padding: SPACING.md, borderRadius: RADIUS.lg,
    backgroundColor: SIMPLE_COLORS.navCard, alignItems: 'center', ...SHADOW.card,
  },
  reportBtnDone: { backgroundColor: '#1E5C48' },
  reportBtnText: { color: '#FFF', fontWeight: '700' },
  bigBanner: {
    borderRadius: RADIUS.lg, borderWidth: 2,
    padding: SPACING.xl, alignItems: 'center', marginBottom: SPACING.md, ...SHADOW.card,
  },
  bigEmoji:    { fontSize: 48, marginBottom: SPACING.sm },
  bigHeadline: { fontSize: 30, fontWeight: '900', textAlign: 'center', letterSpacing: -0.5 },
  bigDetail:   { fontSize: 16, fontWeight: '600', textAlign: 'center', marginTop: SPACING.sm, lineHeight: 24 },
  confRow:     { flexDirection: 'row', gap: 8, marginTop: SPACING.md, alignItems: 'center' },
  confLabel:   { fontSize: 14, fontWeight: '700' },
  confValue:   { fontSize: 22, fontWeight: '900' },
});