# Binary package infrastructure

This directory contains shared infrastructure for the independently installed
RPM and Debian packages. The [openSUSE port](opensuse/README.md) stages the Intel T2
kernel and support packages for OBS. Upstream component recipes live in

- `dsp/packaging/`
- `t2-services/{shared,t2-touchid,t2-ave,t2-journal}/packaging/`

`lifecycle/` supplies owned migration and removal logic and its tests. Each
consumer packages its own runtime copy where appropriate.
