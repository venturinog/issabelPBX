Name:           issabelPBX
Version:        2.13.0
Release:        41
Summary:        issabelPBX

License:        GPL
URL:            www.issabel.org
Source0:        issabelPBX-2.13.0.tar.gz
BuildArch:      noarch

BuildRequires:  bash php-cli
Requires(pre):  asterisk
Requires:       php-cli php-pdo php-mysqlnd php-mbstring mariadb perl-Digest-MD5 perl-URI perl-libwww-perl sox mpg123 perl-LWP-Protocol-https
Requires:       gettext
# The TTS AGI and module need the Piper runtime and the default voices
# (Spanish, English and Portuguese).  The other voices are optional and
# selected from the installer groups (issabel-tts-*) or installed with dnf.
Requires:       issabel-piper
Requires:       issabel-piper-voice-es
Requires:       issabel-piper-voice-en
Requires:       issabel-piper-voice-pt
# issabelpbx_db extends the PEAR DB class (issabelpbx_DB.php:3), and
# db_connect.php requires DB.php on every admin page via bootstrap.php.
# Without /usr/share/pear/DB.php the whole GUI dies with
# 'Class "DB" not found'. No EL10 package provides it
# (dnf provides '*/pear/DB.php' -> no matches), so issabel-pear-DB ships it.
Requires:       issabel-pear-DB

%undefine __brp_mangle_shebangs
%define debug_package %{nil}

%description
issabelPBX

%prep
%setup -q

%build

%install
mkdir -p %{buildroot}/usr/src/issabelPBX
cp -a * %{buildroot}/usr/src/issabelPBX

mkdir -p  %{buildroot}/etc/logrotate.d/
cp        %{buildroot}/usr/src/issabelPBX/build/5.0/files/issabelpbx.logrotate  %{buildroot}/etc/logrotate.d/
chmod 644 %{buildroot}/etc/logrotate.d/*

install -d %{buildroot}/etc/issabel
install -m 644 %{buildroot}/usr/src/issabelPBX/additionals/etc/issabel/piper.conf %{buildroot}/etc/issabel/piper.conf
install -d %{buildroot}/usr/libexec/issabel-tts
install -m 755 %{buildroot}/usr/src/issabelPBX/additionals/usr/libexec/issabel-tts/piper-slots %{buildroot}/usr/libexec/issabel-tts/piper-slots
install -d %{buildroot}/usr/bin
install -m 755 %{buildroot}/usr/src/issabelPBX/additionals/usr/bin/issabel-tts-voice %{buildroot}/usr/bin/issabel-tts-voice

%post

PODIR=/usr/src/issabelPBX

# Size the Piper concurrency pool from this machine. The script only replaces
# "slots = auto"; a numeric value set by the administrator is left untouched.
/usr/libexec/issabel-tts/piper-slots >/dev/null 2>&1 || :

# The historical picotts.agi is no longer shipped; remove a stale copy left by
# an older module install (retrieve_conf only copies, it never deletes).
rm -f /var/lib/asterisk/agi-bin/picotts.agi

killall -q -0 asterisk
if [ $? -eq 0 ]; then
echo "asterisk is up and running"
# EL10 runs MariaDB as mariadbd (no mysqld); accept either process name.
killall -q -0 mysqld || killall -q -0 mariadbd
if [ $? -eq 0 ]; then
echo "mariadb is up and running"
echo "perform installation"
if [ $? -eq 1 ]; then
/usr/src/issabelPBX/framework/install_amp --dbuser=root --installdb --scripted --language=en || :
else
MYSQL_ROOTPWD=`grep mysqlrootpwd= /etc/issabel.conf | sed 's/^mysqlrootpwd=//'`
/usr/src/issabelPBX/framework/install_amp --dbuser=root --dbpass=$MYSQL_ROOTPWD --scripted --language=en || :
fi
PODIR=/var/www/html/admin
else
echo "mariadb is not running, installation process has been skipped"
touch /installamp
fi
else
echo "asterisk is not running, installation process has been skipped"
touch /installamp
fi

# Resolve [voice] default_lang = auto from the system/GUI language. The CLI
# leaves a concrete value untouched, so an administrator choice survives.
/usr/bin/issabel-tts-voice default --from-gui >/dev/null 2>&1 || :

# Compile .po files to .mo
for A in `find $PODIR -name \*.po`
do
POFILE=${A}
MOFILE=${POFILE%.po}.mo
PODIR=${A%$POFILE}
if ! sudo -u asterisk msgfmt $POFILE -o $MOFILE; then
    echo "WARNING: msgfmt failed for $POFILE (catalog not compiled)" >&2
fi
done

chmod 644 /etc/logrotate.d/issabelpbx.logrotate

%files
/usr/src/issabelPBX/
%config(noreplace) /etc/logrotate.d/issabelpbx.logrotate
%config(noreplace) /etc/issabel/piper.conf
/usr/libexec/issabel-tts/piper-slots
/usr/bin/issabel-tts-voice

%doc

%changelog
* Tue Dec 29 2026 Issabel Foundation <info@issabel.org> - 2.13.0-41
- Apply the Issabel 6 Alpha fixes for PHP 8.3, Asterisk 24 and PJSIP:
  error handler traces, MIME control flow, ODBC and queue generation,
  NoCDR replacement, ring group and Follow Me returns, outbound route
  sub-contexts, PJSIP auth and TLS transport, CEL payload persistence,
  MixMonitor/parking recording, paging autoanswer and trunkbalance mysqli.

* Thu Nov 19 2026 Issabel Foundation <info@issabel.org> - 2.13.0-40
- IVR: enable "Use Vosk Grammar" by default and migrate the installs that still
  hold the old default (off in value and defaultval), preserving an explicit
  choice. Without the phrase list Vosk runs with open vocabulary and the IVR
  misrecognizes most spoken options.
- IVR: trim and de-duplicate the comma-separated Spoken field when building the
  phrase list and when matching the recognized result, so "one, sales" behaves
  like "one,sales" and empty alternatives are ignored. The input placeholder
  now shows the expected format.

* Thu Nov 19 2026 Issabel Foundation <info@issabel.org> - 2.13.0-39
- IVR: add a help tooltip on the Spoken column header explaining that several
  words can be entered for the same option, separated by commas and without
  spaces (for example one,support), and that lowercase should be used. The
  string is translated in es_ES; the other catalogs fall back to English.

* Wed Nov 18 2026 Issabel Foundation <info@issabel.org> - 2.13.0-38
- IVR: keep the Vosk daemon in sync with the IVR configuration. On every apply
  the dialplan generator starts and enables issabel-vosk-server when at least
  one IVR has speech recognition enabled and spoken options, and stops and
  disables it otherwise, so the service only runs when it is actually used.
  The call goes through the privileged helper voskctl; without the Vosk packages
  nothing happens and the IVR keeps working without speech recognition.

* Wed Nov 18 2026 Issabel Foundation <info@issabel.org> - 2.13.0-37
- IVR: split Text to Speech and Speech Recognition (ASR) into their own
  sections and add an Enabled switch to each one, off by default and with a
  CPU/RAM warning in the help. With ASR off the Spoken inputs are disabled and
  the generated dialplan does not use speech recognition; with TTS off the
  language and text fields are disabled and the greeting is not synthesized.
  New `tts_enabled` and `asr_enabled` columns; existing IVRs that already used
  either feature are migrated as enabled.

* Wed Nov 18 2026 Issabel Foundation <info@issabel.org> - 2.13.0-36
- IVR: add a per-IVR speech recognition (ASR) language, independent from the
  TTS language. New `asr_lang` column, a select in the IVR form limited to the
  installed Vosk models, and Set(SPEECH_ENGINE(language)) in the generated
  dialplan. Empty keeps the previous behaviour (res-speech-vosk.conf
  [general]). See VOSKtodo.md.

* Wed Nov 18 2026 Issabel Foundation <info@issabel.org> - 2.13.0-35
- Include the Portuguese voice in the default TTS set. The baseline now
  installs the Spanish, English and Brazilian Portuguese Piper voices.

* Wed Nov 18 2026 Issabel Foundation <info@issabel.org> - 2.13.0-34
- Require only the Spanish and English Piper voices. The other voices are
  optional and selected from the installer TTS groups or installed with dnf.

* Tue Nov 17 2026 Issabel Foundation <info@issabel.org> - 2.13.0-33
- install_amp no longer aborts on an Asterisk release above a hard-coded
  maximum. Asterisk 11 is now the minimum accepted version and anything newer
  than the latest tested release (24) only logs a warning, so a new Asterisk
  no longer makes firstboot fail with an opaque exit status right after the
  "Installing IssabelPBX" notice.

* Fri Nov 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-32
- Default MODULE_REPO and the public IP lookup use the issabel.ar hosts.

* Fri Nov 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-31
- Merge upstream 2.13.0.0 (PJSIP trunk identification, endpoint identifier
  order and reviewed Git module deployments). Trunks gain an optional
  Identify By setting that maps to identify_by, and a SIP Server Port that is
  honoured in contact and registration destinations, including IPv6 and
  outbound proxies. The generator no longer emits an identify object for
  receive-registration trunks without a static server, so a registration
  trunk is not silently downgraded to IP matching. Trunk and PJSIP Settings
  forms validate identification methods, ports, authentication requirements
  and the global endpoint identifier order before saving, and report errors
  in the page instead of writing unusable configuration. PJSIP Settings adds
  the global Endpoint Identifier Order field, generated as
  pjsip_global_additional.conf and included from the shipped pjsip.conf, with
  a guard that refuses to remove a method still used by a trunk. Adds
  core/tests/pjsip-trunks.php (46 checks) and the tools/deploy-modules helper
  with its own test suite.

* Wed Nov 11 2026 Issabel Foundation <info@issabel.org> - 2.13.0-30
- Fix the Add Outbound Route page on a fresh install. The trunk map was only
  built inside the core_trunks_listbyid() loop, so with no trunks configured
  count() received null and PHP 8 aborted the page with a TypeError before
  config.php could print the header, menu and footer; the page came out
  unstyled and the Modern theme tab kept the previous title. Initialize the
  trunk arrays and guard the empty route list and deleted-trunk references so
  the page also stops logging PHP 8 warnings.

* Wed Nov 11 2026 Issabel Foundation <info@issabel.org> - 2.13.0-29
- Make the IVR Text to Speech text field as wide as the select boxes and show
  five lines, so longer greetings are editable without scrolling.

* Sat Nov 07 2026 Issabel Foundation <info@issabel.org> - 2.13.0-28
- Add Text to Speech support to the IVR greeting. The prompt is generated as a
  cached audio file in custom/tts when the IVR is saved or the dialplan is
  applied, so Background/SpeechBackground and the retry announcements keep
  working without per-call synthesis.

* Fri Nov 06 2026 Issabel Foundation <info@issabel.org> - 2.13.0-27
- Make the Piper language selectable from the TTS, recordings and announcement
  GUIs without entering a .onnx file name. The shared voices.json catalog
  resolves language codes to model files; TTS entries can override the engine
  language through the existing tts_parameters column, and the calendar no
  longer keeps duplicate language maps. [voice] default_lang = auto follows the
  system/GUI language at runtime, while a concrete code pins it. Add
  issabel-tts-voice for list, test and default-language support tasks.

* Fri Nov 06 2026 Issabel Foundation <info@issabel.org> - 2.13.0-26
- Unify the TTS AGI under issabel-tts.agi and remove picotts.agi. One script
  now serves announcements, calendar reminders and recordings with a single
  contract (engine, base64 command and parameters, gui, interrupt keys, digit
  routing and speed), and the Piper voice map lives in one engine class
  shipped with the framework. Add a Piper concurrency pool sized from MemTotal
  and the CPU count at install time, a per-hash lock and atomic publication so
  two identical cache misses cannot synthesize twice or stream a partial file.

* Thu Nov 05 2026 Issabel Foundation <info@issabel.org> - 2.13.0-25
- Replace Pico TTS with Piper in picotts.agi, which keeps its historical name
  for announcement and calendar callfiles. The AGI selects one of the six
  packaged voices from the language prefix, caches by voice and speed, and uses
  absolute /usr/bin/piper and /usr/bin/sox paths. The TTS module drops the Pico
  engine, defaults to Piper, includes the voice in its cache key, and fixes the
  missing breaks in the cloud engines. Existing pico rows are migrated on
  module install. Add the Piper runtime and voice set as requirements.

* Fri Oct 30 2026 Issabel Foundation <info@issabel.org> - 2.13.0-24
- Align the tag, extension number and name of the right-hand navigation list
  into fixed columns, and ellipsize long names with a full-name tooltip.

* Fri Oct 30 2026 Issabel Foundation <info@issabel.org> - 2.13.0-23
- Add a "Migrate to WebRTC Device" / "Migrate to Generic Device" link to
  PJSIP extensions. It pre-fills the device form with the target values and
  the admin still has to review and submit it. The WebRTC preset and the
  migration share one helper, so they cannot diverge, and WebRTC devices also
  get direct_media=no now. WebRTC extensions are tagged WebRTC instead of
  pjsip in the navigation list. Translated to all shipped locales.

* Sat Oct 24 2026 Issabel Foundation <info@issabel.org> - 2.13.0-22
- Fix the device secret and AMPMGRPASS obfuscation: modern-bridge forces
  color !important on #page_body inputs, so the value was painted in normal
  text color. Hide it with -webkit-text-fill-color and a much heavier
  text-shadow.

* Thu Oct 22 2026 Issabel Foundation <info@issabel.org> - 2.13.0-21
- Ring Groups and VM Blast: fix a PHP 8 TypeError that aborted the add page
  when no group existed. '' == 0 is false since PHP 8, so the legacy fallback
  evaluated '' + 1; the suggested number now falls back to 600 (500) again.

* Fri Oct 16 2026 Issabel Foundation <info@issabel.org> - 2.13.0-20
- Fix the PBX admin navbar burger color in light mode: Bulma pins it white
  with .navbar.is-dark .navbar-burger (0,3,0), so match that selector.

* Fri Oct 16 2026 Issabel Foundation <info@issabel.org> - 2.13.0-19
- Use the theme surface for the PBX admin navbar (including its collapsed
  burger menu) and for section titles, instead of brand purple.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-18
- Apply the Modern theme mode received from the framework tab shell.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-17
- Read the requested element ID before FreePBX overwrites request variables.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-16
- Preserve the requested extension ID in PBX tab metadata.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-15
- Separate PBX list and element tab identities and report localized page metadata.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-14
- Add the shared PBX tab bridge for page identity and deduplication.

* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-13
- Modern bridge: theme bare content h5 section headers (.content h5), used by
  the System Recordings step headers, whose mainstyle #eee strip was unreadable
  in dark mode. Theme the Bulma file upload widget (.file-cta/.file-name), also
  used by backup restore and bulkdids.
* Tue Oct 13 2026 Issabel Foundation <info@issabel.org> - 2.13.0-12
- Modern bridge: theme the right drawer tab (#collapsemenuicon.menu_icon,
  created by pbxlib.js at runtime) with theme tokens instead of the fixed
  #eee/#000 from mainstyle.css, so it matches the action bar in dark mode.
  Drop the unused .xxxopenbtn rule.
* Sun Oct 11 2026 Issabel Foundation <info@issabel.org> - 2.13.0-11
- Add cache-busting (load_version + filectime) to the modern-bridge.css and
  fonts.css links, like mainstyle.css, so browsers pick up the updated files
  after an upgrade instead of serving a cached copy.

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-10
- Modern bridge: make FreePBX core forms readable in both themes. Fix page
  headings (mainstyle gray), the collapsible section h5 background, the native
  .componentSelect, and the action-bar buttons (Submit/Reset/Delete/Back) with
  the brand palette. Paint the active module dropdown item with a soft brand
  wash instead of mainstyle's #4b0884.
- Modern bridge: theme the Chosen widgets (control, drop panel and the blue
  #428bca highlight), the right drawer (#rnavadd, current item, open tab) and
  the native form color-scheme. Use the official brand purple (#572364).

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-9
- %post: detect MariaDB via mariadbd (EL10 no longer runs mysqld), so install_amp
  no longer skips and refreshes /var/www/html/admin. Drop the speculative
  dark-shim "hardening" that chased a deployment artifact.
- Modern bridge: give the navbar a min-height and accent the brand icon; style
  the dashboard System Statistics (.infobox/.databox bars) for both themes.

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-8
- Allow .woff2 (and .otf) in admin/.htaccess: webfonts were returning 403, so
  Inter and Font Awesome failed to load. Harden the dark shim over mainstyle.css
  (h5/.h5, .ui-dialog, .table.is-borderless, dashboard widgets, links).

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-7
- Bridge: give Bulma buttons a subtle default surface and force white text on the
  primary/danger/success/info variants (readable in light and dark).

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-6
- Modern bridge: brand the FreePBX chrome (Bulma navbar is-dark -> Issabel purple)
  and add a dark shim over mainstyle.css so surfaces and text stay readable in dark.

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-5
- Make the PBX admin work offline: vendor Font Awesome 4.7.0, Inter/Noto Sans
  fonts and jQuery UI 1.8.9 locally, and drop the external CDNs (maxcdn,
  googleapis, Google Fonts) from header.php/issabelpbx.php.

* Sat Oct 10 2026 Issabel Foundation <info@issabel.org> - 2.13.0-4
- Add the "Modern" theme bridge (modern-bridge.css + header.php detection): when
  the issabel-framework "modern" theme is installed, the PBX admin adopts the
  Issabel brand and follows the framework light/dark mode (localStorage/postMessage).

* Fri Oct 09 2026 Issabel Foundation <info@issabel.org> - 2.13.0-3
- Add the missing gettext header (charset=UTF-8) to four .po catalogs
  (asternicivr en_US/es_ES, backup pt_BR, admin amp pt_BR) so msgfmt compiles
  them instead of failing with "input file doesn't contain a header entry with
  a charset specification".
* Fri Oct 09 2026 Issabel Foundation <info@issabel.org> - 2.13.0-2
- Require the unversioned PHP packages (php-*, 8.3 on EL10) instead of the
  versioned php8.4-*, which conflict with the PHP 8.3 in the netinstall base.
