
// TruScan/FrontEnd/Service/settingsContent.js
// Help Center / Privacy / Terms / About text in English ('en') and Tagalog ('tl').
export const SETTINGS_CONTENT = {
  en: {
    faqs: [
      { q: 'How does TruScan detect scams?',
        a: 'TruScan uses a machine learning model (TF-IDF with a linear SVM) to analyze messages for common Filipino scam indicators — urgency phrases, OTP requests, suspicious short links, and more.' },
      { q: 'Is my scanned message stored or shared?',
        a: 'No. A message you scan is only sent to the analysis engine to get a result. It is never saved anywhere unless you choose to submit it as a report to the community database.' },
      { q: 'What should I do if I get a SCAM result?',
        a: "Don't click any links, don't share personal or financial information, and consider blocking the sender. You can also report it from the Reports tab to help protect others." },
      { q: 'What does "Outside scope" mean?',
        a: 'TruScan only gives a result for the sixteen scam categories it was built for. If a message, e-mail or link matches none of them, TruScan does not guess: it shows "Outside scope" with no safe or scam result. That is not a sign that the message is safe. Please file a report so the team can review it and consider adding that type later.' },
      { q: 'Can TruScan scan images or screenshots?',
        a: 'Not yet — TruScan currently analyzes pasted text only (SMS content, email content, or a link). Screenshot scanning may be added in a future update.' },
      { q: 'Why did a safe-looking message get flagged?',
        a: 'The detection engine errs on the side of caution, so borderline messages may be marked suspicious even if they turn out to be fine. If you believe a result is wrong, you can report it for review.' },
    ],
    privacy: `TruScan does not require an account and does not collect your name, phone number, or email address.

Message text and the sender you scan (but don't report) are sent only to the analysis server to produce a result and are not stored.

When you choose to submit a report, the message text, the sender you entered, the type and category you picked, and your optional remark are saved anonymously in the community database for review by the TruScan administrators. Please remove personal details, such as your own phone number, account numbers, or passwords, before reporting.

To limit abuse, the server briefly counts requests per network address in its memory. This is not saved in the database.

We do not sell or share any data with third parties. Report data is used solely to improve scam detection accuracy and to warn others about active scam patterns.`,
    limits: `SCOPE
TruScan analyzes text that you paste: the body of an SMS or an e-mail, a web link, and the sender (the SMS sender name or number, or the e-mail address). It covers sixteen scam categories: financial and e-wallet, government impersonation, courier and delivery, job and employment, lottery and prize, gambling and betting, online shopping, investment, phishing, smishing, romance and dating, personal impersonation, online loan, travel and accommodation, SIM swap and account takeover, and charity and donation scams. Each category covers the usual types of that scam, such as fake parcel notices, advance fees, fake logins or fake winner notices. Phishing (links) and Smishing (SMS) are channels that cut across the other categories. TruScan has very few training examples of romance and charity scams, so results for those carry a limited-coverage note. A message, e-mail or link that matches none of these sixteen categories is outside the scope of the system. TruScan then shows "Outside scope" and gives no safe or scam result, because it only judges what it was built and trained for. Anything shown as outside scope is not proof of safety. Please file a report so the administrators can review it and consider extending the scope in a future version. It supports English, Tagalog and Taglish. TruScan is an informative security utility for general users, and a separate web Admin Panel is used by administrators to review reports.

MODEL
- The result comes from a TF-IDF and Linear Support Vector Machine model that reads the wording of a message. It only knows the words and phrases it learned from its training data.
- The model was trained offline on a fixed dataset. It does not learn from your scans. New scam wording may be missed until administrators verify reports and the model is retrained and redeployed.
- The confidence is the model's probability estimate, not a guarantee. The High, Medium and Low cutoffs apply only to the dataset and model version used in this study.
- Only English, Tagalog and Taglish are supported. Other Philippine languages, such as Hiligaynon, Cebuano and Ilokano, are not. Explanations are shown in English or Tagalog only.
- The indicators show the words that pushed the result, taken from the weights the model learned. They are not written by an AI chatbot, they do not describe the patterns common to each scam category, and they do not compare the message with recently reported messages.

PROCESS
- For messages and e-mails you must type the sender: the name or number it came from, or the full e-mail address. A link is checked by its own web address.
- After the model gives its score, a source check compares the sender and the link domains with a list of verified sources. A verified sender lowers the risk to Low only when the message has no unofficial links, does not ask for an OTP, PIN, password, payment or reply, and its wording matches that sender's known legitimate messages. If the wording matches but the message asks for any of these, the risk is capped at Medium. If the wording does not match, the model's level is kept. Known legitimate messages are stored for 31 of the 65 verified sources, so a real message from another source, or one worded very differently, may still be flagged.
- The source check cannot detect a spoofed sender. It does not check full e-mail headers, attachments or sender authentication. Its list only covers the 65 sources the researchers could confirm. The developers update it with each new release; it cannot be edited from the Admin Panel.
- A link on an official domain is not proof of safety when the website lets other people publish pages.
- A link is judged from its text and domain only. TruScan does not open the page behind it and does not use outside reputation services such as Google Safe Browsing or VirusTotal.
- A legitimate message copied word for word and sent from another number is judged by its content alone.
- The source check cannot verify a personal mobile number, such as that of a delivery rider, a recruiter or a receptionist who texts for a company. Such a number is shown as unverified. This is neutral, not a sign of a scam, and it never lowers the risk level. The message is judged by its content.
- Reports are not verified automatically. An administrator reviews each report, and verified reports are used to retrain the model offline.

SYSTEM
- An internet connection is required. Nothing is classified offline.
- TruScan does not read your SMS inbox, intercept messages or calls, or block anything. It does not handle payments or transfers.
- TruScan does not change the security settings of your phone and is not an anti-malware scanner. It does not file complaints, freeze accounts or trace the people behind a scam.
- The app is an Android APK distributed outside app stores. An iOS version is outside this study.
- Anything outside the sixteen categories is out of scope and gets no result, such as scams by voice call, scams carried out only on social media, online marketplaces or in person, malicious apps and files, QR codes, attachments, voice or video content including deepfakes, greetings and ordinary conversations, promotions or announcements that match none of the sixteen categories, and messages that exist only as images or screenshots. Report it from the result screen so future versions can cover it.

USERS AND ADMINISTRATORS
- A result is a guide, not a guarantee. Verify anything that involves money or personal details through the official app or website.
- The app has no accounts and keeps no scan history. Only reports you choose to submit are saved, anonymously.
- The Admin Panel has a single administrator role.
- Administrators review reports and set the final label. Their decisions are limited to the reports they have reviewed.`,
    terms: `By using TruScan, you agree to use the app responsibly and to submit reports in good faith to help protect the community.

TruScan provides scam-likelihood analysis as a helpful guide, not a guarantee. Always use your own judgment before acting on a message, and verify anything financial through official channels.

Submitting false or malicious reports, or attempting to disrupt the service, may result in restricted access.

TruScan is provided "as is" without warranty of any kind. The developers are not liable for losses resulting from scams that were not detected, or from decisions made based on app results.`,
    about: `TruScan v1.1.0

A mobile application for scam and phishing content detection using an AI-based Risk Analyzer for Filipino users.

Developed as a thesis project. Uses a TF-IDF and Linear SVM model combined with a verified-source check to rate messages and links as High, Medium or Low risk.

Tech stack: React Native, FastAPI + Scikit-learn, Firebase Firestore.`,
  },
  tl: {
    faqs: [
      { q: 'Paano natutuklasan ng TruScan ang panloloko?',
        a: 'Gumagamit ang TruScan ng machine learning model (TF-IDF at linear SVM) para suriin ang mga mensahe para sa karaniwang palatandaan ng panloloko sa Pilipinas — mga salitang nagmamadali, paghingi ng OTP, kahina-hinalang maiikling link, at iba pa.' },
      { q: 'Sine-save o ibinabahagi ba ang mensaheng sinuri ko?',
        a: 'Hindi. Ang mensaheng sinuri mo ay ipinapadala lamang sa makinang nagsusuri para makakuha ng resulta. Hindi ito sine-save kahit saan maliban kung pipiliin mong isumite ito bilang ulat sa database ng komunidad.' },
      { q: 'Ano ang gagawin ko kung PANLOLOKO ang resulta?',
        a: 'Huwag pindutin ang anumang link, huwag magbigay ng personal o pinansyal na impormasyon, at isaalang-alang ang pag-block sa nagpadala. Maaari mo rin itong iulat sa tab ng Ulat para makatulong na protektahan ang iba.' },
      { q: 'Ano ang ibig sabihin ng "Labas sa saklaw"?',
        a: 'Resulta lamang ang ibinibigay ng TruScan para sa labing-anim na kategorya ng panloloko na binuo nito. Kung walang tugma ang mensahe, e-mail o link sa alinman sa mga ito, hindi manghuhula ang TruScan: ipapakita nito ang "Labas sa saklaw" na walang resultang ligtas o panloloko. Hindi ito tanda na ligtas ang mensahe. Mangyaring magsumite ng ulat para masuri ng team at maisaalang-alang ang ganoong uri sa hinaharap.' },
      { q: 'Kaya bang suriin ng TruScan ang mga larawan o screenshot?',
        a: 'Hindi pa — sinusuri lamang ng TruScan ang inilagay na teksto (laman ng SMS, laman ng email, o link). Maaaring idagdag ang pagsusuri ng screenshot sa susunod na update.' },
      { q: 'Bakit may mensaheng mukhang ligtas pero namarkahan?',
        a: 'Mas pinipili ng sistema ang mag-ingat, kaya maaaring mamarkahang kahina-hinala ang mga mensaheng hindi tiyak kahit ligtas pala. Kung sa tingin mo ay mali ang resulta, maaari mo itong iulat para suriin.' },
    ],
    privacy: `Hindi nangangailangan ng account ang TruScan at hindi nito kinokolekta ang iyong pangalan, numero ng telepono, o email address.

Ang teksto ng mensahe at ang nagpadala na sinuri mo (pero hindi iniulat) ay ipinapadala lamang sa server na nagsusuri para makakuha ng resulta at hindi sine-save.

Kapag pinili mong magsumite ng ulat, ang teksto ng mensahe, ang nagpadalang inilagay mo, ang uri at kategoryang pinili mo, at ang opsyonal mong puna ay sine-save nang hindi nagpapakilala sa database ng komunidad para suriin ng mga tagapamahala ng TruScan. Alisin muna ang mga personal na detalye, tulad ng sarili mong numero ng telepono, numero ng account, o password, bago mag-ulat.

Para maiwasan ang pang-aabuso, saglit na binibilang ng server sa memorya nito ang mga kahilingan ayon sa network address. Hindi ito sine-save sa database.

Hindi namin ibinebenta o ibinabahagi ang anumang data sa ibang partido. Ang data ng ulat ay ginagamit lamang para mapabuti ang pagtuklas ng panloloko at para balaan ang iba tungkol sa mga kasalukuyang panloloko.`,
    limits: `SAKLAW Ang mensahe, e-mail o link na hindi tugma sa alinman sa labing-anim na kategoryang ito ay labas sa saklaw ng sistema. Ipapakita ng TruScan ang "Labas sa saklaw" at walang resultang ligtas o panloloko, dahil ang sinusuri lamang nito ay ang binuo at sinanay para rito. Hindi patunay ng kaligtasan ang labas sa saklaw. Mangyaring magsumite ng ulat para masuri ng mga tagapamahala at maisaalang-alang ang pagpapalawak ng saklaw sa susunod na bersyon.
Sinusuri ng TruScan ang tekstong inilagay mo: ang laman ng SMS o e-mail, isang web link, at ang nagpadala (ang pangalan o numero ng nagpadala ng SMS, o ang e-mail address). Sakop nito ang labing-anim na kategorya ng panloloko: pinansyal at e-wallet, pagpapanggap na ahensya ng gobyerno, courier at delivery, trabaho at empleyo, loterya at premyo, sugal at pustahan, online na pamimili, pamumuhunan, phishing, smishing, romansa at dating, pagpapanggap bilang ibang tao, online na pautang, biyahe at tuluyan, SIM swap at account takeover, at kawanggawa at donasyon. Sakop ng bawat kategorya ang karaniwang uri nito, tulad ng pekeng abiso ng parcel, paunang bayad, pekeng login o pekeng abiso ng panalo. Ang Phishing (link) at Smishing (SMS) ay mga daluyan na tumatawid sa ibang kategorya. Napakakaunti ng halimbawa ng TruScan sa romansa at kawanggawa, kaya may paalala ng limitadong saklaw ang mga resulta nito. Sinusuportahan nito ang English, Tagalog at Taglish. Ang TruScan ay isang impormatibong gamit pangseguridad para sa mga karaniwang user, at may hiwalay na web Admin Panel na ginagamit ng mga tagapamahala para suriin ang mga ulat.

MODELO
- Ang resulta ay galing sa TF-IDF at Linear Support Vector Machine model na bumabasa sa mga salita ng mensahe. Ang alam lamang nito ay ang mga salita at parirala mula sa training data nito.
- Sinanay ang modelo offline sa isang takdang dataset. Hindi ito natututo mula sa mga ini-scan mo. Maaaring hindi matuklasan ang bagong anyo ng panloloko hangga't hindi napapatunayan ng mga tagapamahala ang mga ulat at nasasanay muli at nai-deploy muli ang modelo.
- Ang kumpiyansa ay tantiya ng probabilidad ng modelo, hindi garantiya. Ang mga hangganan ng Mataas, Katamtaman at Mababa ay umaangkop lamang sa dataset at bersyon ng modelong ginamit sa pag-aaral na ito.
- English, Tagalog at Taglish lamang ang sinusuportahan. Hindi kasama ang ibang wika sa Pilipinas, gaya ng Hiligaynon, Cebuano at Ilokano. Sa English o Tagalog lamang ipinapakita ang mga paliwanag.
- Ipinapakita ng mga indicator ang mga salitang nagtulak sa resulta, batay sa mga timbang na natutunan ng modelo. Hindi ito isinulat ng AI chatbot, hindi nito inilalarawan ang mga karaniwang pattern ng bawat kategorya ng panloloko, at hindi nito inihahambing ang mensahe sa mga kamakailang inulat na mensahe.

PROSESO
- Para sa mga mensahe at e-mail, kailangan mong i-type ang nagpadala: ang pangalan o numero kung saan galing, o ang buong e-mail address. Ang link ay sinusuri ayon sa sarili nitong web address.
- Pagkatapos ng iskor ng modelo, inihahambing ng source check ang nagpadala at ang mga domain ng link sa listahan ng mga beripikadong pinagmulan. Ibinababa lamang sa Mababa ang panganib ng beripikadong nagpadala kapag walang hindi-opisyal na link ang mensahe, hindi ito humihingi ng OTP, PIN, password, bayad o sagot, at tugma ang pananalita nito sa mga kilalang lehitimong mensahe ng nagpadalang iyon. Kung tugma ang pananalita pero humihingi ito ng alinman sa mga ito, hanggang Katamtaman lamang ang panganib. Kung hindi tugma ang pananalita, nananatili ang antas na ibinigay ng modelo. May nakatagong kilalang lehitimong mensahe para sa 31 sa 65 beripikadong pinagmulan, kaya maaari pa ring ma-flag ang totoong mensahe mula sa ibang pinagmulan o ang mensaheng ibang-iba ang pagkakasulat.
- Hindi natutukoy ng source check ang pekeng nagpadala. Hindi nito sinusuri ang buong e-mail header, attachment o authentication ng nagpadala. Ang listahan nito ay sumasaklaw lamang sa 65 pinagmulang napatunayan ng mga mananaliksik. Ina-update ito ng mga developer sa bawat bagong release; hindi ito mababago mula sa Admin Panel.
- Hindi patunay ng kaligtasan ang link sa opisyal na domain kung pinapayagan ng website ang ibang tao na mag-publish ng pahina.
- Hinuhusgahan ang link batay lamang sa teksto at domain nito. Hindi binubuksan ng TruScan ang pahina sa likod nito at hindi ito gumagamit ng panlabas na reputation service gaya ng Google Safe Browsing o VirusTotal.
- Ang lehitimong mensaheng kinopya nang salita por salita at ipinadala mula sa ibang numero ay hinuhusgahan batay lamang sa nilalaman nito.
- Hindi mapapatunayan ng source check ang personal na numero ng mobile, gaya ng sa rider, recruiter o receptionist na nagte-text para sa isang kumpanya. Ipinapakita itong hindi napatunayan. Neutral ito, hindi senyales ng scam, at hindi nito ibinababa ang antas ng panganib. Ang mensahe ay hinuhusgahan batay sa nilalaman nito.
- Hindi awtomatikong napapatunayan ang mga ulat. Sinusuri ng tagapamahala ang bawat ulat, at ang mga napatunayang ulat ay ginagamit para sanayin muli ang modelo offline.

SISTEMA
- Kailangan ng internet connection. Walang sinusuri nang offline.
- Hindi binabasa ng TruScan ang SMS inbox mo, hindi nito hinaharang ang mga mensahe o tawag, at wala itong ibina-block. Hindi ito humahawak ng bayad o paglilipat ng pera.
- Hindi binabago ng TruScan ang mga security setting ng iyong telepono at hindi ito anti-malware scanner. Hindi ito nagsasampa ng reklamo, hindi nagpi-freeze ng account at hindi tumutunton sa mga nasa likod ng panloloko.
- Ang app ay isang Android APK na ipinamamahagi sa labas ng mga app store. Labas sa pag-aaral na ito ang iOS na bersyon.
- Labas sa saklaw ang anumang hindi kabilang sa labing-anim na kategorya at walang ibibigay na resulta, tulad ng panloloko sa tawag, panlolokong ginagawa lamang sa social media, online marketplace o nang personal, mapaminsalang app at file, QR code, attachment, boses o video kabilang ang deepfake, mga pagbati at karaniwang usapan, mga promosyon o anunsyong hindi tugma sa alinman sa labing-anim na kategorya, at mga mensaheng larawan o screenshot lamang. Iulat ito mula sa screen ng resulta para masakop ito ng mga susunod na bersyon.

MGA USER AT TAGAPAMAHALA
- Gabay ang resulta, hindi garantiya. Patunayan ang anumang may kinalaman sa pera o personal na detalye sa opisyal na app o website.
- Walang account ang app at wala itong itinatagong kasaysayan ng scan. Ang mga ulat lamang na pinili mong isumite ang sine-save, nang hindi nagpapakilala.
- Iisa lamang ang tungkulin ng tagapamahala sa Admin Panel.
- Sinusuri ng mga tagapamahala ang mga ulat at itinatakda ang pinal na label. Limitado ang kanilang desisyon sa mga ulat na nasuri nila.`,
    terms: `Sa paggamit ng TruScan, sumasang-ayon kang gamitin ang app nang responsable at magsumite ng ulat nang may mabuting hangarin para protektahan ang komunidad.

Nagbibigay ang TruScan ng pagsusuri sa posibilidad ng panloloko bilang gabay, hindi bilang garantiya. Gamitin palagi ang sarili mong pagpapasya bago kumilos sa isang mensahe, at patunayan ang anumang may kinalaman sa pera sa opisyal na paraan.

Ang pagsusumite ng huwad o mapaminsalang ulat, o pagtatangkang sirain ang serbisyo, ay maaaring magresulta sa paghihigpit ng access.

Ibinibigay ang TruScan nang "kung ano ito" na walang anumang garantiya. Hindi mananagot ang mga developer sa mga pagkalugi mula sa mga panloloko na hindi natuklasan, o sa mga desisyong ibinase sa resulta ng app.`,
    about: `TruScan v1.1.0

Isang mobile application para sa pagtuklas ng panloloko at phishing gamit ang AI-based Risk Analyzer para sa mga Pilipino.

Binuo bilang proyektong tesis. Gumagamit ng TF-IDF at Linear SVM model na sinamahan ng pagsusuri ng beripikadong pinagmulan para markahang Mataas, Katamtaman o Mababa ang panganib ng mga mensahe at link.

Mga gamit: React Native, FastAPI + Scikit-learn, Firebase Firestore.`,
  },
};
