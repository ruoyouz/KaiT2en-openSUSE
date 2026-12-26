# SPDX-License-Identifier: GPL-3.0-or-later
Name:           t2-support
Version:        0.1.0
Release:        0
Summary:        Early input and firmware tools for Intel Macs with Apple T2
License:        GPL-3.0-or-later
URL:            https://github.com/ruoyouz/KaiT2en-openSUSE
Source0:        %{name}-%{version}.tar.bz2
Source1:        90-t2.conf
BuildRequires:  alsa-ucm-conf
BuildRequires:  bash
BuildRequires:  coreutils
BuildRequires:  dracut
BuildRequires:  findutils
BuildRequires:  grep
BuildRequires:  sed
Requires:       bash
Requires:       coreutils
Requires:       dracut
Requires:       sed
Recommends:     t2-alsa-ucm
BuildArch:      noarch

%description
Load the Apple T2 bridge, keyboard, RTC and battery drivers in the
kernel-t2 initramfs. Includes tools for installing locally supplied
Broadcom firmware. Based on KAIT2EN (https://github.com/kaiT2en/KaiT2en-Fedora).

%package -n t2-alsa-ucm
Summary:        ALSA use case profiles for Apple T2 Macs
Requires:       alsa-ucm-conf

%description -n t2-alsa-ucm
ALSA routing for two, four and six channel snd-apple-t2 devices.
Based on KAIT2EN (https://github.com/kaiT2en/KaiT2en-Fedora).

%prep
%autosetup -p1

%build

%install
install -Dm0644 %{SOURCE1} %{buildroot}%{_prefix}/lib/dracut/dracut.conf.d/90-t2.conf
for radio in bt wifi; do
    install -Dm0755 auto-installer/runtime/install-$radio-firmware.sh \
        %{buildroot}%{_sbindir}/t2-install-$radio-firmware
    sed -i '1c#!/bin/bash' %{buildroot}%{_sbindir}/t2-install-$radio-firmware
done
install -d %{buildroot}%{_datadir}/alsa
cp -a modules/apple-t2-alsa-ucm-conf/ucm2 %{buildroot}%{_datadir}/alsa/

%check
bash scripts/tests/wifi-firmware.sh
bash scripts/tests/bt-firmware.sh
bash -eu -c '
    force_drivers=
    add_drivers=
    kernel=7.3.10-1-default
    source %{SOURCE1}
    [[ -z "$force_drivers$add_drivers" ]]
    kernel=7.3.10-1-t2
    source %{SOURCE1}
    [[ $force_drivers == *"apple-t2-bridge apple-t2-vhci-hcd usbhid t2hid t2smc t2sbs"* ]]
    [[ $add_drivers == *" nvme "* ]]
'
for n in 2 4 6; do
    cd %{buildroot}%{_datadir}/alsa/ucm2
    test -s AppleT2/HiFi-x$n.conf
    grep -q "HiFi-x$n.conf" conf.d/AppleT2x$n/AppleT2x$n.conf
done

%files
%license LICENSE LICENSING.md LICENSES/GPL-3.0-or-later.txt
%doc AUTHORS
%{_prefix}/lib/dracut/dracut.conf.d/90-t2.conf
%{_sbindir}/t2-install-bt-firmware
%{_sbindir}/t2-install-wifi-firmware

%files -n t2-alsa-ucm
%license LICENSE LICENSING.md LICENSES/GPL-3.0-or-later.txt
%doc AUTHORS
%{_datadir}/alsa/ucm2/AppleT2/
%{_datadir}/alsa/ucm2/conf.d/AppleT2x*/

%changelog
