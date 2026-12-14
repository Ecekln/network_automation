# Network Automation

Çok üreticili (Cisco, Huawei, FortiGate) ağ cihazları için geliştirilmiş bir **ağ otomasyonu ve izleme** projesi. Yaz stajı kapsamında hazırlanmıştır.

Proje üç ana parçadan oluşur:

- **DevOps / Konfigürasyon yönetimi** – Excel envanterinden Jinja2 şablonlarıyla cihaz konfigürasyonu üretir, SSH (Netmiko) ile cihazlara gönderir, sonucu doğrular ve hata durumunda otomatik geri alma (rollback) yapar.
- **Monitoring** – SNMP ile cihazlardan CPU, bellek, uptime, arayüz durumu, bant genişliği ve arayüz hatalarını toplar; politika tabanlı alarmlar üretir.
- **Web Dashboard** – FastAPI tabanlı arayüz üzerinden cihazlar, izleme sonuçları, alarmlar, otomasyon işlemleri ve ayarlar görüntülenir.

## Özellikler

- Cisco, Huawei ve FortiGate için üreticiye özel komutlar, çıktı ayrıştırıcıları (parser) ve konfigürasyon şablonları
- Hostname, VLAN, SSH, SNMP ve Syslog ayarlarının şablonla üretilmesi
- `--dry-run` ile cihaza dokunmadan ön izleme, `--deploy` ile gerçek gönderim
- Deploy öncesi konfigürasyon yedeği, deploy sonrası doğrulama ve başarısızlıkta rollback
- SNMP collector'ları: sistem, arayüz, bant genişliği, arayüz hataları
- JSON politika dosyalarıyla eşik ve alarm tanımları
- Zamanlayıcı (scheduler) ile belirli aralıklarla izleme (`FAST` / `FULL` profilleri)
- systemd servisi ile sürekli çalışan izleme
- Karanlık/aydınlık tema destekli web arayüzü

## Proje Yapısı

```
automation/
├── main.py                 # SSH ile cihaz sağlık raporu (sürüm, CPU, bellek, portlar)
├── parsers/                # Cisco / Huawei / FortiGate çıktı ayrıştırıcıları
├── templates/              # Jinja2 konfigürasyon şablonları (cisco.j2, huawei.j2, fortigate.j2)
├── utils/                  # Excel okuma, SSH bağlantısı, log döndürme
├── devices/                # Excel envanter dosyaları (repoya dahil değildir)
├── devops/
│   ├── config/             # Konfigürasyon üretme, doğrulama, yedekleme, parola yönetimi
│   ├── deploy/             # Cihazlara konfigürasyon gönderme
│   ├── rollback/           # Durum toplama ve geri alma
│   └── tests/              # Birim testleri
├── monitoring/
│   ├── snmp/               # SNMP istemcisi
│   ├── collectors/         # Veri toplayıcılar
│   ├── policies/           # JSON izleme / alarm politikaları
│   ├── alerts/             # Alarm yönetimi ve kayıtları
│   ├── scheduler/          # Periyodik çalıştırma
│   ├── service/            # Sürekli çalışan izleme servisi
│   └── monitor.py          # Tek seferlik izleme
└── dashboard/              # FastAPI web arayüzü (routes, templates, static)
deployment/systemd/         # systemd servis dosyası
```

## Kurulum

Python 3.12 ile geliştirilmiştir.

```bash
git clone https://github.com/Ecekln/network_automation.git
cd network_automation

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
pip install fastapi uvicorn pydantic pysnmp
```

### Cihaz envanteri

Envanter dosyaları gizli bilgi içerdiği için repoya eklenmemiştir. `automation/devices/` klasörüne şu dosyaları oluşturun:

- `switches.xlsx` – sağlık raporu ve izleme için cihaz listesi
- `configurations.xlsx` – konfigürasyon üretimi ve deploy için cihaz listesi

Kullanılan başlıca sütunlar:

| Sütun | Açıklama |
|---|---|
| `Hostname` | Cihaz adı |
| `IP_Address` | Yönetim IP adresi |
| `Vendor` | `cisco`, `huawei` veya `fortigate` |
| `Username` / `Password` | (İsteğe bağlı) `.env` yoksa kullanılan giriş bilgileri |
| `SNMP_Community` | SNMP community değeri |
| `VLAN_ID` / `VLAN_Name` | Oluşturulacak VLAN |
| `Apply_Hostname`, `SSH_Enable`, `SNMP_Enable`, `Syslog_Enable` | Uygulanacak ayarlar |

### Giriş bilgileri (`.env`)

Proje kök dizininde bir `.env` dosyası oluşturun (repoya eklenmez):

```env
CISCO_USERNAME=kullanici
CISCO_PASSWORD=parola
HUAWEI_USERNAME=kullanici
HUAWEI_PASSWORD=parola
FORTIGATE_USERNAME=kullanici
FORTIGATE_PASSWORD=parola
```

## Kullanım

Tüm komutlar proje kök dizininden çalıştırılır.

**Cihaz sağlık raporu (SSH):**

```bash
python -m automation.main
```

**Konfigürasyon deploy:**

```bash
# Ön izleme
python -m automation.devops.deploy.config_deployer --dry-run --all

# Tek cihaza gönderim
python -m automation.devops.deploy.config_deployer --deploy --device <hostname>

# Belirli üreticinin tüm cihazlarına gönderim
python -m automation.devops.deploy.config_deployer --deploy --vendor cisco
```

**SNMP izleme:**

```bash
# Tek seferlik
python -m automation.monitoring.monitor

# Periyodik
python -m automation.monitoring.scheduler.scheduler --interval-seconds 60 --profile FULL
```

**Web dashboard:**

```bash
uvicorn automation.dashboard.app:app --host 0.0.0.0 --port 8000
```

Ardından tarayıcıda `http://localhost:8000` adresini açın.

**Testler:**

```bash
python -m pytest automation/devops/tests
```

## systemd ile servis olarak çalıştırma

```bash
sudo cp deployment/systemd/network-monitoring.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now network-monitoring.service
```

## Kullanılan Teknolojiler

Python · Netmiko · Jinja2 · pandas / openpyxl · PySNMP · FastAPI · python-dotenv · systemd
