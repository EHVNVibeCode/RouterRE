HV3601P V9.2 - du lieu thu thap truc tiep tu router (192.168.22.253)
=====================================================================
Ngay thu thap: 2026-11-05
Phuong thuc: telnet (admin/admin, uid=0) -> gzip tren router -> hexdump
             -> tai ve qua chinh phien telnet (khong dung FTP/TFTP vi PC
             nam sau NAT, router nhin thay PC la 192.168.22.2).
Moi phan vung deu duoc kiem tra kich vuong bang /proc/mtd va SHA-256.

Cau truc thu muc
----------------
manifest.txt                Bang kich thuoc / magic / SHA-256 / trang thai cua mtd1..mtd11
recon.txt                   Ket qua khao sat live (mount, ifconfig, ps, cmdline, applet...)
proc_all.txt                /proc/mtd, cmdline, mounts, partitions, version, filesystems, devices, lsmod
proc_config.gz              /proc/config.gz (cau hinh kernel dang chay)

mtdN_<ten>.bin              Ban RAW cua tung phan vung (dung cho phan tich offline)
mtdN_<ten>.gz               Ban gzip da dung de truyen (chi de doi chieu; .bin la ban goc)

files/                      Cac tep van ban lay tu rootfs dang chay
  etc/rc                    Script khoi tao chinh (::sysinit:/etc/rc trong inittab)
  etc/init.norm             Nhanh khoi tao binh thuong
  etc/init.debug            Nhanh khoi tao debug
  etc/inittab, fstab, passwd, shadow, group, hosts, services, inetd.conf
  etc/version, oneFirmwareVersion, origin_rc_pax, rdpa_dm_init.sh
  etc/db_default_auto_cfg.xml
  var/hostapd-phy0.conf, var/hostapd-phy1.conf, var/sta-phy1.conf
  tmp/PSD.bin, tmp/cal_wlan0.bin

listing_find.txt            Danh sach duong dan (find) da sap xep, 1203 muc
listing_find_raw.txt        Output tho cua lenh find (giu nguyen thu tu)
listing_ls_binlib.txt       ls -laR /bin /sbin /usr /lib /kmodule /home /config_files
listing_ls_keydirs.txt      ls -laR /etc /config_files /CuInform /usercfg /defcfg /wlan /home /kmodule

Ban do phan vung (tu /proc/mtd, erasesize 0x20000)
--------------------------------------------------
mtd0  Whole flash   0x08000000  128 MB   (khong dump, qua lon)
mtd1  Bootloader    0x00100000    1 MB   magic a6467b41
mtd2  tag           0x00100000    1 MB   magic 33333333
mtd3  wifi          0x00100000    1 MB   dang mount /wlan (rw)
mtd4  usercfg       0x00200000    2 MB   dang mount /usercfg (rw)
mtd5  defcfg        0x00200000    2 MB   dang mount /defcfg (rw)
mtd6  kernel1       0x00360000  3.375 MB  magic 33333333 (header ZTE, payload ma hoa)
mtd7  kernel2       0x00360000  3.375 MB  giong het mtd6 tung byte
mtd8  rootfs        0x01040000 16.25 MB  JFFS2 plaintext, magic 85 19 01 e0, mount / (ro)
mtd9  cuInformbin   0x00500000    5 MB   dang mount /CuInform/bin
mtd10 cuInformconf  0x00100000    1 MB   dang mount /CuInform/conf
mtd11 other         0x00200000    2 MB

Ghi chu ky thuat
----------------
- rootfs tren flash la JFFS2 nhung du lieu da duoc nen san, nen gzip gan nhu
  khong giam (17,039,360 -> 16,313,014 byte).
- mtd6/mtd7 kernel giong nhau hoan toan: SHA-256 d40fff83f6fe52d9...
- BusyBox 1.17.2 thieu: dd, nc, base64, sort, md5sum, find -xdev.
  Co: hexdump, gzip, tar, tftp, wget, lzop.
- Khong dung cach sua bootargs de mo telnet (da lam router khong boot duoc).
  Telnet hien duoc mo qua file cau hinh.
- Tren router da don sach cac tep tam (/tmp, /var khong con pull_*.gz).
