# PRD.md

# Product Requirements Document

## Product Name

Network Topology Mapper

## Product Vision

Memberikan visualisasi jaringan lokal secara otomatis sehingga administrator dapat memahami struktur jaringan tanpa harus membuat diagram secara manual.

---

# Problem Statement

Administrator jaringan sering mengalami kesulitan untuk:

* Mengetahui perangkat yang sedang aktif.
* Mengetahui perubahan perangkat dalam jaringan.
* Membuat dokumentasi topologi jaringan.
* Melacak perangkat yang tidak dikenal.

Proses tersebut biasanya dilakukan secara manual menggunakan kombinasi:

* Ping
* ARP
* Nmap
* Spreadsheet
* Diagram manual

Hal ini memakan waktu dan rentan kesalahan.

---

# Objectives

## Primary Objectives

* Menemukan perangkat secara otomatis.
* Menampilkan topologi jaringan.
* Mengidentifikasi jenis perangkat.
* Menyimpan histori perubahan jaringan.

## Secondary Objectives

* Monitoring real-time.
* Export dokumentasi.
* Menjadi dasar untuk monitoring jaringan yang lebih kompleks.

---

# Target Users

## Network Administrator

Mengelola jaringan sekolah atau kantor.

## IT Support

Mendiagnosis masalah jaringan.

## Students

Belajar konsep topologi jaringan.

---

# User Stories

### Discovery

Sebagai administrator,
saya ingin melihat seluruh perangkat aktif,
agar saya mengetahui siapa yang terhubung ke jaringan.

### Identification

Sebagai administrator,
saya ingin mengetahui jenis perangkat,
agar saya dapat membedakan router, switch, dan client.

### Visualization

Sebagai administrator,
saya ingin melihat topologi jaringan dalam bentuk graf,
agar lebih mudah dipahami.

### History

Sebagai administrator,
saya ingin melihat riwayat perubahan jaringan,
agar dapat melakukan audit.

### Export

Sebagai administrator,
saya ingin mengunduh diagram topologi,
agar dapat dimasukkan ke dokumentasi.

---

# Functional Requirements

## FR-01 Discovery

Sistem harus mampu menemukan perangkat aktif pada subnet lokal.

## FR-02 Device Information

Sistem harus menampilkan:

* IP Address
* MAC Address
* Hostname
* Vendor

## FR-03 Classification

Sistem harus mengklasifikasikan perangkat sebagai:

* Router
* Switch
* PC
* Laptop
* Smartphone
* Printer
* Server
* Unknown

## FR-04 Visualization

Sistem harus menampilkan graf topologi.

## FR-05 Search

Sistem harus menyediakan pencarian perangkat.

## FR-06 History

Sistem harus menyimpan histori perubahan.

## FR-07 Real-Time

Sistem harus memperbarui data secara otomatis.

## FR-08 Export

Sistem harus dapat mengekspor topologi ke PNG, SVG, dan JSON.

---

# Non-Functional Requirements

## Performance

* Scan subnet /24 < 30 detik.
* Render graf < 2 detik.

## Scalability

* Minimal 500 perangkat.

## Reliability

* Uptime backend > 99%.

## Security

* Read-only discovery.
* Tidak melakukan eksploitasi perangkat.

## Usability

* UI dapat digunakan tanpa pelatihan khusus.

---

# Success Metrics

## Discovery Accuracy

> 90%

## Classification Accuracy

> 80%

## Dashboard Load Time

< 2 detik

## Scan Duration

< 30 detik untuk subnet /24

---

# Out of Scope

Versi 1.0 tidak mencakup:

* NetFlow
* Traffic monitoring
* IDS/IPS
* Vulnerability scanning
* Multi-site topology
* Cloud network discovery

---

# Release Plan

## v1.0

Discovery + Visualization

## v1.1

SNMP Enhancement

## v1.2

LLDP/CDP Discovery

## v2.0

Advanced Monitoring
