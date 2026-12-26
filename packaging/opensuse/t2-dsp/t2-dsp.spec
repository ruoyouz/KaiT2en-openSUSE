# SPDX-License-Identifier: GPL-3.0-or-later
# Based on KAIT2EN, Copyright (C) 2026 André Eikmeyer <andre.eikmeyer@kait2en.org>
Name:           t2-dsp
Version:        0.1.0
Release:        0
Summary:        PipeWire speaker and microphone profiles for Apple T2 Macs
License:        GPL-3.0-or-later
URL:            https://github.com/ruoyouz/KaiT2en-openSUSE
Source0:        %{name}-%{version}.tar.bz2
BuildRequires:  fdupes
BuildRequires:  make
BuildRequires:  python3
BuildRequires:  udev
BuildRequires:  wireplumber
Requires:       lv2-bankstown
Requires:       lv2-lsp-plugins
Requires:       pipewire
Requires:       pipewire-modules-0_3
Requires:       pipewire-pulseaudio
Requires:       pipewire-spa-plugins-0_2
Requires:       python3
Requires:       t2-alsa-ucm
Requires:       udev
Requires:       wireplumber >= 0.5.8
Requires(post): python3
Requires(preun): python3
BuildArch:      noarch

%description
Model-specific PipeWire DSP graphs, FIR data and WirePlumber policy
for snd-apple-t2. Based on KAIT2EN (https://github.com/kaiT2en/KaiT2en-Fedora).

%prep
%autosetup

%build
%make_build -C dsp

%install
%make_install -C dsp LIBEXECDIR=%{_libexecdir}
sed -i '1c#!/bin/bash' %{buildroot}%{_libexecdir}/t2-dsp/package-actions
sed -i '1c#!/usr/bin/python3' %{buildroot}%{_libexecdir}/t2-dsp/lifecycle.py

%fdupes %{buildroot}%{_datadir}/t2-dsp/profiles

%check
make -C dsp test
# Check the real DMI mapping in a staged filesystem.
mkdir -p test-root/sys/class/dmi/id test-root/usr/share test-root/var/log
cp -r %{buildroot}%{_datadir}/t2-dsp test-root/usr/share/
echo 'MacBookPro16,3' > test-root/sys/class/dmi/id/product_name
T2_DSP_TEST_ROOT="$PWD/test-root" bash %{buildroot}%{_libexecdir}/t2-dsp/package-actions configure
cmp test-root/etc/pipewire/pipewire.conf.d/51-t2-dsp.conf test-root/usr/share/t2-dsp/pipewire/16_3.conf

%post -p /bin/bash
bash %{_libexecdir}/t2-dsp/package-actions configure

%preun -p /bin/bash
if [[ $1 == 0 ]]; then
    bash %{_libexecdir}/t2-dsp/package-actions removed
fi

%files
%doc AUTHORS dsp/README.md
%license %{_datadir}/licenses/t2-dsp/
%{_datadir}/t2-dsp/
%dir %{_datadir}/wireplumber/wireplumber.conf.d
%{_datadir}/wireplumber/wireplumber.conf.d/51-t2-dsp.conf
%{_datadir}/wireplumber/scripts/t2-default-output.lua
%{_prefix}/lib/udev/rules.d/89-t2-dsp.rules
%{_libexecdir}/t2-dsp/

%changelog
