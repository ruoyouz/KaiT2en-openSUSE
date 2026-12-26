# SPDX-License-Identifier: MIT
Name:           lv2-bankstown
Version:        1.1.0
Release:        0
Summary:        LV2 bass enhancement plugin for PipeWire audio graphs
License:        MIT AND (MIT OR Apache-2.0) AND Unicode-3.0
URL:            https://github.com/chadmed/bankstown
Source0:        https://static.crates.io/crates/bankstown-lv2/bankstown-lv2-%{version}.crate
Source1:        vendor.tar.bz2
Source2:        Cargo.lock
BuildRequires:  cargo
BuildRequires:  fdupes
BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  rust
ExclusiveArch:  x86_64

%description
Bankstown is a psychoacoustic bass enhancement LV2 plugin used by the
T2 Mac PipeWire profiles.

%prep
%setup -q -n bankstown-lv2-%{version} -a 1
cp %{SOURCE2} Cargo.lock

%build
CARGO_PROFILE_RELEASE_STRIP=symbols cargo build --release --frozen

%check
cargo test --release --frozen

%install
%make_install LIBDIR=%{_libdir}
mkdir -p %{buildroot}%{_licensedir}/%{name}/notices
for crate in vendor/*; do
    mkdir "%{buildroot}%{_licensedir}/%{name}/notices/${crate##*/}"
    find "$crate" -maxdepth 1 -iname 'license*' -type f -exec cp {} "%{buildroot}%{_licensedir}/%{name}/notices/${crate##*/}/" \;
done
%fdupes %{buildroot}%{_licensedir}/%{name}/notices

%files
%license LICENSE
%license %{_licensedir}/%{name}/notices/
%doc README.md
%dir %{_libdir}/lv2
%{_libdir}/lv2/bankstown.lv2/

%changelog
