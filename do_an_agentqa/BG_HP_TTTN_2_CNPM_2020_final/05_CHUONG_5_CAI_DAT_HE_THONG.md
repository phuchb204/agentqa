# CHƯƠNG 5: CÀI ĐẶT HỆ THỐNG

> Trích từ: `D:\WORK\PTTK\TÀI LIỆU MÔN HỌC\BG HP TTTN 2 CNPM 2020 final.pdf` (trang 116-170) | Chuyển đổi: 2026-09-13 | Ảnh trong `images/`
> File mục lục: [00_INDEX.md](00_INDEX.md)

## Mục lục chương

- 5.1 TỔ CHỨC DỰ ÁN (trang 116)
- 5.2 CÀI ĐẶT CÁC MODUL (trang 117)
  - 5.2.1 Chức năng đăng kí học (trang 117)
  - 5.2.2 Chức năng nhập điểm (trang 143)
  - 5.2.3 Chức năng xem thống kê (trang 150)
- 5.3 KIỂM THỬ ĐƠN VỊ (trang 158)
  - 5.3.Xây dựng bộ test case cho kiểm thử đơn vị (trang 159)
  - 5.3.2 Cài đặt kiểm thử đơn vị (trang 160)
- 5.4 CÂU HỎI ÔN TẬP (trang 170)

## Trang 116

Chương 5. Cài đặt hệ thống
CHƯƠNG 5: CÀI ĐẶT HỆ THỐNG
5.1 TỔ CHỨC DỰ ÁN
Dự án trong Eclipse được tổ chức như Hình 5.1:
• Các lớp thực thể và điều khiển để trong thư mục \java resources, chia nhỏ thành các
package con tương ứng: model, dao.
• Các trang jsp để trong thư mục \Web content, phần xử lí đăng nhập để ở thu mục chung
này, các phần xử lí riêng có thể để vào các thư mục con. Ví dụ, phần xử lí các chức năng
của sinh viên thì để vào thư mục con \sv
• Các thư viện (file .jar) của kết nối CSDL, Junit thì add vào phần libraries của java
resources, đồng thời copy vào thư mục \Web content\WEB-INF\lib
Hình 5.1: Tổ chức thư mục dự án web trong
Eclipse
115

![Trang 116 - img_p116_01.jpg|468x898](images/img_p116_01.jpg)

## Trang 117

Chương 5. Cài đặt hệ thống
5.2 CÀI ĐẶT CÁC MODUL
Nội dung phần này sẽ trình bày cài đặt 3 chức năng: sinh viên đăng kí, giảng viên nhập điểm
LHP, và quản lí xem thống kê loại học lực. Tuy nhiên:
• Phần thực thể không trình bày code ở đây và coi như bài tập đơn giản cho người đọc.
• Chức năng nhập điểm và xem thống kê chỉ được cài đặt phần DAO, phần JSP cũng coi
như là bài tập cho người đọc.
• Riêng chức năng sinh viên đăng kí được trình bày đầy đủ DAO và các trang JSP.
• Phần JSP chỉ sử dụng JSP đơn giản nhất mà chưa áp dụng framwork nào vào với mục
đích chính là minh họa nghiệp vụ. Cho nên cũng chưa có xử lí html/css. Người đọc có thể
áp dụng thêm vào để tăng tính thẩm mỹ của phần giao diện.
• Người đọc cần chỉnh sửa thông tin kết nối vào CSDL (dbUrl và dbClass, username,
password) trong lớp DAO cho phù hợp với cấu hình CSDL trên máy mình
• Nếu người đọc đổi tên bảng/tên cột trong CSDL thì phải cập nhật tương ứng trong các
câu lệnh SQL.
• Các lớp DAO có sử dụng store procedure thì ngay sau code của lớp sẽ là code của các
Store Procedure tương ứng được gọi trong lớp đó.
5.2.1 Chức năng đăng kí học
Lớp DAO.java
package dao;
import java.sql.Connection;
import java.sql.DriverManager;
public class DAO {
public static Connection con;
public DAO(){
if(con == null){
String dbUrl = "jdbc:mysql://localhost:3307/qldktc?
autoReconnect=true&useSSL=false";
String dbClass = "com.mysql.jdbc.Driver";
try {
Class.forName(dbClass);
con = DriverManager.getConnection (dbUrl, "root",
"Cnpm@2020?");
}catch(Exception e) {
e.printStackTrace();
}
}
116

## Trang 118

Chương 5. Cài đặt hệ thống
}
}
Lớp ThanhvienDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import model.Hoten;
import model.Thanhvien;
public class ThanhvienDAO extends DAO{
public ThanhvienDAO() {
super();
// TODO Auto-generated constructor stub
}
public boolean kiemtraDangnhap(Thanhvien tv){
boolean kq = false;
if(tv.getUsername().contains("true") ||
tv.getUsername().contains("=")||
tv.getPassword().contains("true") ||
tv.getPassword().contains("=")) return false;
String sql = "{call kiemtraDN(?,?)}"; //su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setString(1,tv.getUsername());
cs.setString(2,tv.getPassword());
ResultSet rs = cs.executeQuery();
if(rs.next()){
tv.setId(rs.getInt("id"));
tv.setVaitro(rs.getString("vaitro"));
//hoten
Hoten ht = new Hoten();
ht.setHodem(rs.getString("hodem"));
ht.setTen(rs.getString("ten"));
tv.setHoten(ht);
kq = true;
}
}catch(Exception e){
e.printStackTrace();
kq = false;
}
return kq;
}
}
117

## Trang 119

Chương 5. Cài đặt hệ thống
CREATE DEFINER=`root`@`localhost` PROCEDURE `kiemtraDN`(IN usr VARCHAR(255), IN pwd
VARCHAR(255))
BEGIN
SELECT * FROM tblthanhvien
WHERE username = usr AND password = pwd;
END
Lớp KihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Hocki;
import model.Kihoc;
import model.Namhoc;
public class KihocDAO extends DAO{
public KihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* Lay danh sach cac hoc ki dang mo cho sinh vien chon dang ki hoc
* @return danh sach ki hoc dang mo dang ki
*/
public ArrayList<Kihoc> getKihocdangki(){
ArrayList<Kihoc> kq=null;
String sql = "{call kiDangDK()}"; //su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Kihoc>();
Kihoc kh = new Kihoc();
kh.setId(rs.getInt("idkihoc"));
//nam hoc
Namhoc nh = new Namhoc();
nh.setId(rs.getInt("idnamhoc"));
nh.setTen(rs.getString("namhoc"));
kh.setNamhoc(nh);
//hoc ki
Hocki hk = new Hocki();
118

## Trang 120

Chương 5. Cài đặt hệ thống
hk.setId(rs.getInt("idhocki"));
hk.setTen(rs.getString("hocki"));
kh.setHocki(hk);
kq.add(kh);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `kiDangDK`()
BEGIN
SELECT a.id as idnamhoc, a.ten as namhoc, b.id as idhocki,
b.ten as hocki, c.id as idkihoc
FROM tblnamhoc a, tblhocki b, tblkihoc c
WHERE c.idnamhoc = a.id AND c.idhocki = b.id AND c.dangdk = 1;
END
Lớp SinhvienKhoaDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Hoten;
import model.Khoa;
import model.Sinhvien;
import model.SinhvienKhoa;
public class SinhvienKhoaDAO extends DAO{
public SinhvienKhoaDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay danh sach cac khoa/nganh ma sinh vien dang hoc de chon dang ki hoc
* @param idSV: id cua sinh vien
* @return danh sach cacs doi tuong SinhvienKhoa
*/
public ArrayList<SinhvienKhoa> getNganhcuaSV(int idSV){
ArrayList<SinhvienKhoa> kq = null;
String sql = "{call nganhcuaSV(?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
119

## Trang 121

Chương 5. Cài đặt hệ thống
cs.setInt(1, idSV);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<SinhvienKhoa>();
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(rs.getInt("idsvk"));
// sinh vien
Sinhvien sv = new Sinhvien();
sv.setId(rs.getInt("id"));
sv.setMasv(rs.getString("masv"));
//hoten
Hoten ht = new Hoten();
ht.setHodem(rs.getString("hodem"));
ht.setTen(rs.getString("ten"));
sv.setHoten(ht);
svk.setSinhvien(sv);
//khoa
Khoa k = new Khoa();
k.setId(rs.getInt("idkhoa"));
k.setTen(rs.getString("tenkhoa"));
svk.setKhoa(k);
kq.add(svk);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `nganhcuaSV`(IN idSV INT)
BEGIN
SELECT a.id as idkhoa, a.ten as tenkhoa, b.id as idsvk,
c.masv, d.*
FROM tblkhoa a, tblsinhvienkhoa b, tblsinhvien c, tblthanhvien d
WHERE b.idsinhvien = idSV AND b.idkhoa = a.id
AND b.danghoc = 1 AND c.idthanhvien =idSV
AND d.id = idSV;
END
Lớp MonhocKihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
120

## Trang 122

Chương 5. Cài đặt hệ thống
import model.Kihoc;
import model.Monhoc;
import model.MonhocKihoc;
public class MonhocKihocDAO extends DAO{
public MonhocKihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* Lay danh sach cac mon hoc duoc day trong hoc ki @idKihoc
* @param idSVK: id cua sinh vien theo khoa/nganh hoc
* @param idKihoc: id cua ki hoc dang chon
* @return danh sach cac mon hoc duoc phep
*/
public ArrayList<MonhocKihoc> getMHcuaSV(int idSVK, int idKihoc){
ArrayList<MonhocKihoc> kq = null;
String sql = "{call MHmaSVduocDK(?,?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idSVK);
cs.setInt(2, idKihoc);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<MonhocKihoc>();
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(rs.getInt("idmhkh"));
//mon hoc
Monhoc mh = new Monhoc();
mh.setId(rs.getInt("idmh"));
mh.setTen(rs.getString("tenmh"));
mh.setSoTC(rs.getInt("sotc"));
mhkh.setMonhoc(mh);
//ki hoc
Kihoc kh = new Kihoc();
kh.setId(idKihoc);
mhkh.setKihoc(kh);
kq.add(mhkh);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
121

## Trang 123

Chương 5. Cài đặt hệ thống
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `MHmaSVduocDK`(IN idSVK INT, IN idKihoc
INT)
BEGIN
DROP TEMPORARY TABLE IF EXISTS ketquamon;
CREATE TEMPORARY TABLE ketquamon AS
SELECT l.idmonhoc, SUM(k.diem*l.tile) as ketqua
FROM tblmonhoc h, tbldangkihoc i, tblketqua k, tblmonhocdaudiem l
WHERE i.idsinhvienkhoa =idSVK AND k.iddangkihoc = i.id
AND l.id = k.idmonhocdaudiem
GROUP BY l.idmonhoc;
DROP TEMPORARY TABLE IF EXISTS idmondaqua;
CREATE TEMPORARY TABLE idmondaqua AS
SELECT idmonhoc FROM ketquamon WHERE ketqua >=4;
DROP TEMPORARY TABLE IF EXISTS idmonchuaqua;
CREATE TEMPORARY TABLE idmonchuaqua AS
SELECT idmonhoc FROM ketquamon WHERE ketqua <4;
SELECT a.id as idmhkh, b.id as idmh, b.ten as tenmh, b.sotc
FROM tblmonhockihoc a, tblmonhoc b
WHERE a.idkihoc = idKihoc AND b.id = a.idmonhoc
AND b.id NOT IN (SELECT idmonhoc FROM ketquamon WHERE ketqua >=4)
AND (b.id IN (SELECT idmonhoc FROM idmonchuaqua) OR
((SELECT g.idmontienquyet
FROM tblmontienquyet g
WHERE g.idmonhoc = b.id) IN (SELECT idmonhoc FROM idmondaqua))
OR b.id NOT IN (SELECT idmonhoc FROM tblmontienquyet));
END
Lớp LophocphanDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Kihoc;
import model.Lophocphan;
import model.Monhoc;
import model.MonhocKihoc;
public class LophocphanDAO extends DAO{
public LophocphanDAO() {
super();
// TODO Auto-generated constructor stub
}
122

## Trang 124

Chương 5. Cài đặt hệ thống
/**
* lay danh sach cac lop hoc phan cua @idMHKH ma sinh vien @idSVK
* @param idMHKH: id cua mon hoc ki hoc
* @param idSVK: id cua sinh vien khoa
* @return: danh sach lop hoc phan con co the dang ki duoc
*/
public ArrayList<Lophocphan> getLHPchoSVdangki(int idSVK, int idMHKH){
ArrayList<Lophocphan> kq = null;
String sql = "{call LHPchoSVdangki(?,?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idSVK);
cs.setInt(2, idMHKH);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Lophocphan>();
Lophocphan lhp = new Lophocphan();
lhp.setId(rs.getInt("id"));
lhp.setTen(rs.getString("ten"));
lhp.setSisotoida(rs.getInt("sisotoida"));
lhp.setSisothucte(rs.getInt("sisothuc"));
//monhockihoc
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(idMHKH);
//monhoc
Monhoc mh = new Monhoc();
mh.setId(rs.getInt("idmh"));
mh.setTen(rs.getString("tenmh"));
mh.setSoTC(rs.getInt("sotc"));
mhkh.setMonhoc(mh);
//kihoc
Kihoc kh = new Kihoc();
kh.setId(rs.getInt("idkihoc"));
mhkh.setKihoc(kh);
lhp.setMonhocKihoc(mhkh);
kq.add(lhp);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `LHPchoSVdangki`(IN idSVK int,IN idMHKH
123

## Trang 125

Chương 5. Cài đặt hệ thống
int)
BEGIN
DECLARE idKH INT;
SELECT idkihoc INTO idKH
FROM tblmonhockihoc WHERE id = idMHKH;
DROP TEMPORARY TABLE IF EXISTS slotdadangki;
CREATE TEMPORARY TABLE slotdadangki AS
SELECT a.idtuan, a.idngay, a.idkip
FROM tbllichhoc a, tbllophocphan b, tbldangkihoc c, tblmonhockihoc d
WHERE d.idkihoc = idKH AND b.idmonhockihoc = d.id
AND a.idlophocphan = b.id AND c.idlophocphan = b.id
AND c.idsinhvienkhoa = idSVK;
DROP TEMPORARY TABLE IF EXISTS lhpchuaday;
CREATE TEMPORARY TABLE lhpchuaday AS
SELECT a.id, a.ten, a.sisotoida, a.idmonhockihoc,
COUNT(e.id) as sisothuc
FROM tbllophocphan a LEFT JOIN tbldangkihoc e
ON e.idlophocphan = a.id
WHERE a.idmonhockihoc = idMHKH
GROUP BY a.id
HAVING a.sisotoida > sisothuc;
SELECT a.*, b.idkihoc, d.id as idmh, d.ten as tenmh, d.sotc
FROM lhpchuaday a, tblmonhockihoc b, tblmonhoc d
WHERE a.id NOT IN
(SELECT b.id FROM tbllichhoc b, slotdadangki c
WHERE b.idtuan = c.idtuan AND
b.idngay = c.idngay AND b.idkip = c.idkip)
AND b.id = a.idmonhockihoc AND d.id = b.idmonhoc;
END
Lớp LichhocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Giangvien;
import model.Hoten;
import model.Kiphoc;
import model.Lichhoc;
import model.Lophocphan;
import model.Ngayhoc;
import model.Phonghoc;
import model.Tuanhoc;
124

## Trang 126

Chương 5. Cài đặt hệ thống
public class LichhocDAO extends DAO{
public LichhocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay danh sach cac kip hoc cua lop hoc phan @idLHP
* @param idLHP: id lop hoc phan
* @return danh sach cac kip hoc, moi kip hoc tuong ung mot lich hoc
*/
public ArrayList<Lichhoc> getLHcuaLHP(int idLHP){
ArrayList<Lichhoc> kq = null;
String sql = "{call LichLHP(?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idLHP);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Lichhoc>();
Lichhoc lh = new Lichhoc();
lh.setId(rs.getInt("id"));
lh.setTen(rs.getString("ten"));
//lop hoc phan
Lophocphan lhp = new Lophocphan();
lhp.setId(idLHP);
lh.setLophocphan(lhp);
//giang vien
Giangvien gv = new Giangvien();
gv.setId(rs.getInt("idgiangvien"));
Hoten ht = new Hoten();
ht.setHodem(rs.getString("hodemgv"));
ht.setTen(rs.getString("tengv"));
gv.setHoten(ht);
lh.setGiangvien(gv);
//Phong hoc
Phonghoc ph = new Phonghoc();
ph.setId(rs.getInt("idphonghoc"));
ph.setTen(rs.getString("tenphong"));
lh.setPhonghoc(ph);
//Tuan hoc
Tuanhoc tu = new Tuanhoc();
tu.setId(rs.getInt("idtuan"));
tu.setTen(rs.getString("tentuan"));
lh.setTuanhoc(tu);
//Ngay hoc
125

## Trang 127

Chương 5. Cài đặt hệ thống
Ngayhoc ng = new Ngayhoc();
ng.setId(rs.getInt("idngay"));
ng.setTen(rs.getString("tenngay"));
lh.setNgayhoc(ng);
//Kip hoc
Kiphoc ki = new Kiphoc();
ki.setId(rs.getInt("idkip"));
ki.setTen(rs.getString("tenkip"));
lh.setKiphoc(ki);
kq.add(lh);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `LichLHP`(IN idLHP int)
BEGIN
SELECT a.*, b.ten as tengv, b.hodem as hodemgv, c.ten as tenphong,
d.ten as tentuan, e.ten as tenngay, f.ten as tenkip
FROM tbllichhoc a, tblthanhvien b, tblphonghoc c,
tbltuan d, tblngay e, tblkip f
WHERE a.idlophocphan = idLHP AND b.id = a.idgiangvien
AND c.id = a.idphonghoc AND d.id = a.idtuan
AND e.id = a.idngay AND f.id = a.idkip;
END
Lớp DangkihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Dangkihoc;
import model.Daudiem;
import model.Hoten;
import model.Ketqua;
import model.Khoa;
import model.Kihoc;
import model.Lophocphan;
import model.Monhoc;
import model.MonhocDaudiem;
import model.MonhocKihoc;
import model.Sinhvien;
126

## Trang 128

Chương 5. Cài đặt hệ thống
import model.SinhvienKhoa;
public class DangkihocDAO extends DAO{
public DangkihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay danh sach cac lop hoc phan ma @idSVK da dang ki trong hoc ki @idKihoc
* @param idSVK: id sinh vien khoa
* @param idKihoc: id ki hoc
* @return dang sach dang ki hoc
*/
public ArrayList<Dangkihoc> getDKcuaSV(int idSVK, int idKihoc){
ArrayList<Dangkihoc> kq = null;
String sql = "{call DKcuaSVtheoKi(?,?)}";// su dung stored procedure
LichhocDAO ld = new LichhocDAO();
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idSVK);
cs.setInt(2, idKihoc);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Dangkihoc>();
Dangkihoc dk = new Dangkihoc();
dk.setId(rs.getInt("id"));
//lop hoc phan
Lophocphan lhp = new Lophocphan();
lhp.setId(rs.getInt("idlhp"));
lhp.setTen(rs.getString("tenlhp"));
lhp.setDsLichhoc(ld.getLHcuaLHP(lhp.getId()));//get lich
//monhockihoc
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(rs.getInt("idmhkh"));
//monhoc
Monhoc mh = new Monhoc();
mh.setId(rs.getInt("idmh"));
mh.setTen(rs.getString("tenmh"));
mh.setSoTC(rs.getInt("sotc"));
mhkh.setMonhoc(mh);
//kihoc
Kihoc kh = new Kihoc();
kh.setId(idKihoc);
mhkh.setKihoc(kh);
lhp.setMonhocKihoc(mhkh);
127

## Trang 129

Chương 5. Cài đặt hệ thống
dk.setLophocphan(lhp);
//sinhvienkhoa
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(idSVK);
//sinh vien
Sinhvien sv = new Sinhvien();
sv.setId(rs.getInt("idsinhvien"));
svk.setSinhvien(sv);
//khoa
Khoa k = new Khoa();
k.setId(rs.getInt("idkhoa"));
svk.setKhoa(k);
dk.setSinhvienKhoa(svk);
kq.add(dk);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
public boolean luuDKcuaSV(ArrayList<Dangkihoc> listDK){
if((listDK == null)|| (listDK.size() ==0)) return false;
boolean kq = false;
String sqlXoa = "DELETE FROM tbldangkihoc WHERE idsinhvienkhoa=?
AND idlophocphan IN "
+ "(SELECT a.id FROM tbllophocphan a, tblmonhockihoc b
WHERE b.idkihoc = ? AND a.idmonhockihoc=b.id)";
String sqlThem = "INSERT INTO tbldangkihoc(idsinhvienkhoa,
idlophocphan) VALUES(?,?)";
try{
this.con.setAutoCommit(false);
//xoa het dang ki cu
int idSVK = listDK.get(0).getSinhvienKhoa().getId();
int idKihoc = listDK.get(0).getLophocphan().
getMonhocKihoc().getKihoc().getId();
PreparedStatement psXoa = con.prepareStatement(sqlXoa);
psXoa.setInt(1, idSVK);
psXoa.setInt(2, idKihoc);
psXoa.executeUpdate();
//them lai dang ki nhu dang ki moi
for(Dangkihoc dk : listDK){
PreparedStatement psThem = con.prepareStatement(sqlThem);
psThem.setInt(1, dk.getSinhvienKhoa().getId());
128

## Trang 130

Chương 5. Cài đặt hệ thống
psThem.setInt(2, dk.getLophocphan().getId());
psThem.executeUpdate();
}
this.con.commit();//cmt dong nay ney chay che do JUnit test
kq=true;
}catch(Exception e){
try{
this.con.rollback();//cmt dong nay ney chay che do JUnit
test
}catch(Exception ee){
kq=false;
ee.printStackTrace();
}
e.printStackTrace();
}finally{
try{
this.con.setAutoCommit(true);//cmt dong nay neu chay che
do JUnit test
}catch(Exception e){
kq=false;
e.printStackTrace();
}
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `DKcuaSVtheoKi`(IN idSVK int, IN idKihoc
int)
BEGIN
SELECT a.*, c.id as idmhkh, d.id as idmh, d.ten as tenmh, d.sotc,
b.id as idlhp, b.ten as tenlhp, e.idkhoa,
e.nienkhoa, e.idsinhvien, f.masv, g.hodem, g.ten as tensv
FROM tbldangkihoc a, tbllophocphan b, tblmonhockihoc c,
tblmonhoc d, tblsinhvienkhoa e, tblsinhvien f, tblthanhvien g,
tblkhoa h
WHERE a.idsinhvienkhoa = idSVK AND b.id = a.idlophocphan
AND c.id = b.idmonhockihoc AND c.idkihoc = idKihoc
AND d.id = c.idmonhoc AND e.id=a.idsinhvienkhoa
AND f.idthanhvien = e.idsinhvien AND g.id=e.idsinhvien
AND h.id = e.idkhoa;
END
Trang gddangnhap.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.ArrayList,dao.*,model.*"%>
129

## Trang 131

Chương 5. Cài đặt hệ thống
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>Dang nhap</title>
</head>
<body>
<%
if(request.getParameter("err") !=null &&
request.getParameter("err").equalsIgnoreCase("timeout")){
%> <h4>Hết phiên làm việc. Làm ơn đăng nhập lại!</h4><%
}else if(request.getParameter("err") !=null &&
request.getParameter("err").equalsIgnoreCase("fail")){
%> <h4 color="red">Sai tên đăng nhập/mật khẩu!</h4><%
}
%>
<h2> Đăng nhập </h2>
<form name="dangnhap" action="doDangnhap.jsp" method="post">
<table border="0">
<tr>
<td>Tên đăng nhập:</td>
<td><input type="text" name="username" id="username"
required /></td>
</tr>
<tr>
<td>Mật khẩu:</td>
<td><input type="password" name="password" id="password"
required /></td>
</tr>
<tr>
<td></td>
<td><input type="submit" value="Đăng nhập" /></td>
</tr>
</table>
</form>
</body>
</html>
Trang doDangnhap.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.ArrayList,dao.*,model.*"%>
<%
String username = (String)request.getParameter("username");
String password = (String)request.getParameter("password");
Thanhvien tv = new Thanhvien();
130

## Trang 132

Chương 5. Cài đặt hệ thống
tv.setUsername(username);
tv.setPassword(password);
ThanhvienDAO dao = new ThanhvienDAO();
boolean kq = dao.kiemtraDangnhap(tv);
if(kq && (tv.getVaitro().equalsIgnoreCase("sinhvien"))){
session.setAttribute("sinhvien", tv);
response.sendRedirect("sv\\gdchinhsv.jsp");
}else if(kq &&(tv.getVaitro().equalsIgnoreCase("giangvien"))){
session.setAttribute("giangvien", tv);
response.sendRedirect("gv\\gdchinhgv.jsp");
}else{
response.sendRedirect("gddangnhap.jsp?err=fail");
}
%>
Trang gdChinhSV.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<%@include file ="../header.jsp" %>
<title>Trang chu sinh vien</title>
</head>
<body>
<%
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
%>
<h2> Trang chủ sinh viên </h2>
<button onclick="openPage('gdchonnganh.jsp')">Đăng kí học</button>
</body>
</html>
Trang gdChonnganh.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
131

## Trang 133

Chương 5. Cài đặt hệ thống
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>Chon nganh hoc</title>
</head>
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
//lay danh sach nganh hoc cua sinh vien
ArrayList<SinhvienKhoa> listNganh = (new
SinhvienKhoaDAO()).getNganhcuaSV(sv.getId());
session.setAttribute("listSVK", listNganh);
//lay danh sach ki hoc dang mo dang ki
ArrayList<Kihoc> listKi = (new KihocDAO()).getKihocdangki();
%>
<body>
<h2> Chọn ngành </h2>
<form name="chonnganh" action="gddangki.jsp" method="post">
<table border="0">
<tr>
<td>Chọn ngành:</td>
<td><select name="nganh" size=1 >
<option value="-1" selected>--chọn ngành--</option>
<% for(SinhvienKhoa svk: listNganh){%>
<option value="<%=svk.getId()%>"><
%=svk.getKhoa().getTen() %></option>
<%}
%>
</select>
</td>
</tr>
<tr>
<td>Chọn kì học:</td>
<td><select name="kihoc" size=1 >
<option value="-1" selected>--chọn kì học--
</option>
<% for(Kihoc k: listKi){
String ten = k.getHocki().getTen()+" -
"+k.getNamhoc().getTen();%>
<option value="<%=k.getId()%>"><%=ten
%></option>
<%}
%>
</select>
</td>
132

## Trang 134

Chương 5. Cài đặt hệ thống
</tr>
<tr>
<td></td>
<td><input type="submit" value="Vào đăng kí" /></td>
</tr>
</table>
</form>
</body>
</html>
Trang gdDangki.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<%@include file ="../header.jsp" %>
<title>Dang ki hoc</title>
</head>
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
ArrayList<Dangkihoc> listDK = null;
SinhvienKhoa svk = null;
//kiem tra cach trang nay bi goi
String action = request.getParameter("action");
if ((action == null)||(action.trim().length() ==0)) {//goi tu trang chon nganh
//lay du lieu nganh hoc va ki hoc
int idSVK = Integer.parseInt(request.getParameter("nganh"));
int idKihoc = Integer.parseInt(request.getParameter("kihoc"));
session.setAttribute("idSVK", idSVK);
session.setAttribute("idKihoc", idKihoc);
//lay thong tin sinh vien + nganh hoc
ArrayList<SinhvienKhoa> listSVK =
(ArrayList<SinhvienKhoa>)session.getAttribute("listSVK");
for(SinhvienKhoa tmp:listSVK)
if(tmp.getId() == idSVK){
svk = tmp;
}
//lay danh sach dang ki cua sinh vien, neu co
listDK = (new DangkihocDAO()).getDKcuaSV(idSVK, idKihoc);
133

## Trang 135

Chương 5. Cài đặt hệ thống
} else if (action.equalsIgnoreCase("them")) {// goi tu trang chon lop hoc phan
listDK = (ArrayList<Dangkihoc>)session.getAttribute("dangkihoc");
if(listDK == null) listDK = new ArrayList<Dangkihoc>();
svk = (SinhvienKhoa)session.getAttribute("sinhvienkhoa");
ArrayList<Lophocphan> listLHP =
(ArrayList<Lophocphan>)session.getAttribute("listLHP");
int idLHP = Integer.parseInt(request.getParameter("idlhp"));
boolean daTontaiLHP = false;
for(Dangkihoc dk:listDK){
if(dk.getLophocphan().getId() == idLHP){
daTontaiLHP = true;
break;
}
}
if(!daTontaiLHP){
//tao dang ki moi
Dangkihoc dkMoi = null;
for (Lophocphan lhp : listLHP)
if (lhp.getId() == idLHP) {
dkMoi = new Dangkihoc();
dkMoi.setLophocphan(lhp);
dkMoi.setSinhvienKhoa(svk);
}
//kiem tra co phai sua dang ki cu khong
boolean daTontaiMHKH = false;
int index = 0;
for (Dangkihoc dk : listDK) {
if (dk.getLophocphan().getMonhocKihoc().getId() == dkMoi
.getLophocphan().getMonhocKihoc().getId()) {
listDK.remove(dk);
break;
}
index++;
}
//them dang ki moi vao danh sach
listDK.add(index, dkMoi);
}
} else if (action.equalsIgnoreCase("xoa")) {// goi tu trang dang ki, de xoa
listDK = (ArrayList<Dangkihoc>)session.getAttribute("dangkihoc");
if (listDK == null)
listDK = new ArrayList<Dangkihoc>();
svk = (SinhvienKhoa)session.getAttribute("sinhvienkhoa");
int idLHP = Integer.parseInt(request.getParameter("idlhp"));
for (Dangkihoc dk : listDK)
if (dk.getLophocphan().getId() == idLHP) {
listDK.remove(dk);
134

## Trang 136

Chương 5. Cài đặt hệ thống
break;
}
}
session.setAttribute("sinhvienkhoa", svk);
session.setAttribute("dangkihoc", listDK);
%>
<body>
<h2> Đăng kí học </h2>
<table border="0">
<tr> <td>
<%if(svk != null){ %>
<p/>Họ tên: <%=svk.getSinhvien().getHoten().getHodem() %> <
%=svk.getSinhvien().getHoten().getTen() %>
<p/>Mã: <%=svk.getSinhvien().getMasv() %>
<p/>Ngành: <%=svk.getKhoa().getTen() %>
<%} %>
</td>
</tr>
<tr><td>
<h3> Các môn đã đăng kí: </h3>
</td>
</tr>
<tr> <td> <table style="border: 1px solid black;border-collapse: collapse;" >
<thead><td style="border: 1px solid black; padding:0 15px 0 15px;">T.T</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Mã môn học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Tên môn học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Tên lớp học phần</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Xem lịch</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Sửa</td>
<td style="border: 1px solid black;padding:0 15px 0 15px;">Xóa</td>
</thead>
<% int soTC =0;
if(listDK != null)
for(int i=0; i<listDK.size(); i++){
soTC += listDK.get(i).getLophocphan().getMonhocKihoc().getMonhoc().getSoTC();
%>
<tr>
<td style="text-align:center; padding:0 15px 0 15px;"><%=(i+1) %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listDK.get(i).getLophocphan().getMonhocKihoc().getMonhoc().getId() %></td>
<td style="padding:0 15px 0 15px;"><
%=listDK.get(i).getLophocphan().getMonhocKihoc().getMonhoc().getTen() %></td>
<td style="padding:0 15px 0 15px;"><%=listDK.get(i).getLophocphan().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;">
<a href="gdxemlich.jsp?idlhp=<%=listDK.get(i).getLophocphan().getId()%>">Xem
lịch</a></td>
<td style="text-align:center; padding:0 15px 0 15px;">
135

## Trang 137

Chương 5. Cài đặt hệ thống
<a href="gdchonlhp.jsp?idmhkh=<
%=listDK.get(i).getLophocphan().getMonhocKihoc().getId()%>">Sửa</a></td>
<td style="text-align:center; padding:0 15px 0 15px;">
<a href="gddangki.jsp?action=xoa&&idlhp=<%=listDK.get(i).getLophocphan().getId()%>"
onclick="return confirm('Bạn muốn xóa lớp học phần khỏi danh sách đăng
kí?');">Xóa</a></td>
</tr>
<%} %>
</table>
<p/>Tổng số tín chỉ: <%=soTC%>
</td>
</tr>
<tr>
<td>
<button onclick="openPage('gdchinhsv.jsp')">Về trang chính</button>
<button onclick="openPage('gdchonmh.jsp')">Chọn tiếp</button>
<button onclick="openPage('doluudk.jsp')">Lưu đăng kí</button>
</td>
</tr>
</table>
</body>
</html>
Trang gdChonMH.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>Chon mon hoc</title>
</head>
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
//lay du lieu nganh hoc va ki hoc
int idSVK = (int)session.getAttribute("idSVK");
int idKihoc = (int)session.getAttribute("idKihoc");
//lay danh sach mon hoc duoc dang ki
ArrayList<MonhocKihoc> listMHKH = (new MonhocKihocDAO()).getMHcuaSV(idSVK, idKihoc);
//loai bo cac mon hoc da dang ki
136

## Trang 138

Chương 5. Cài đặt hệ thống
ArrayList<Dangkihoc> listDK =
(ArrayList<Dangkihoc>)session.getAttribute("dangkihoc");
if(listDK != null)
for(int i=0; i<listMHKH.size(); i++){
boolean daDK = false;
for(Dangkihoc dk:listDK)
if(dk.getLophocphan().getMonhocKihoc().getId() ==
listMHKH.get(i).getId()){
daDK = true;
break;
}
if(daDK){
listMHKH.remove(i);
//if(i>0)
i--;
}
}
session.setAttribute("listMHKH", listMHKH);
%>
<body>
<h2> Chọn môn học </h2>
<table style="border: 1px solid black;border-collapse: collapse;">
<thead><td style="border: 1px solid black; padding:0 15px 0 15px;">T.T</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Mã môn học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Tên môn học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Số tín chỉ</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Chọn</td>
</thead>
<%
if(listMHKH != null)
for(int i=0; i<listMHKH.size(); i++){
%>
<tr>
<td style="text-align:center; padding:0 15px 0 15px;"><%=(i+1) %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listMHKH.get(i).getMonhoc().getId() %></td>
<td style="padding:0 15px 0 15px;"><%=listMHKH.get(i).getMonhoc().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listMHKH.get(i).getMonhoc().getSoTC() %></td>
<td style="text-align:center; padding:0 15px 0 15px;">
<a href="gdchonlhp.jsp?idmhkh=<%=listMHKH.get(i).getId()%>">Chọn</a></td>
</tr>
<%} %>
</table>
<br/>
<button type="button" name="back" onclick="history.back()">Quay lại</button>
</body>
137

## Trang 139

Chương 5. Cài đặt hệ thống
</html>
Trang gdChonLHP.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>Chon lop hoc phan</title>
</head>
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
//lay du lieu nganh hoc va ki hoc
int idSVK = (int)session.getAttribute("idSVK");
int idMHKH = Integer.parseInt(request.getParameter("idmhkh"));
//lay danh sach mon hoc duoc dang ki
ArrayList<Lophocphan> listLHP = (new LophocphanDAO()).getLHPchoSVdangki(idSVK,
idMHKH);
//loai cac LHP trung lich voi cac lop da hoc
ArrayList<Dangkihoc> listDK =
(ArrayList<Dangkihoc>)session.getAttribute("dangkihoc");
if((listDK !=null) && (listLHP !=null)){
ArrayList<Lichhoc> lichdachon = new ArrayList<Lichhoc>();
LichhocDAO lhdao = new LichhocDAO();
for(Dangkihoc dk:listDK){
lichdachon.addAll(lhdao.getLHcuaLHP(dk.getLophocphan().getId()));
}
for(int i=0; i<listLHP.size(); i++){
ArrayList<Lichhoc> listLH = lhdao.getLHcuaLHP(listLHP.get(i).getId());
boolean ok = true;
for(Lichhoc lhmoi:listLH){
for(Lichhoc lhdk:lichdachon)
if(lhmoi.getTuanhoc().equals(lhdk.getTuanhoc()) &&
lhmoi.getNgayhoc().equals(lhdk.getNgayhoc())
&&
lhmoi.getKiphoc().equals(lhdk.getKiphoc())){
ok = false;
break;
}
if(!ok) break;
138

## Trang 140

Chương 5. Cài đặt hệ thống
}
if(!ok){
listLHP.remove(i);
i--;
}
}
}
session.setAttribute("listLHP", listLHP);
%>
<body>
<%if(listLHP != null){
%>
<h2> Chọn lớp học phần </h2>
<table style="border: 1px solid black;border-collapse: collapse;">
<thead><td style="border: 1px solid black; padding:0 15px 0 15px;">T.T</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Mã lớp học phần</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Tên lớp học phần</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Sĩ số tối đa</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Sĩ số thực</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Lịch học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Chọn</td>
</thead>
<%
for(int i=0; i<listLHP.size(); i++){
%>
<tr>
<td style="text-align:center; padding:0 15px 0 15px;"><%=(i+1) %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><%=listLHP.get(i).getId()
%></td>
<td style="padding:0 15px 0 15px;"><%=listLHP.get(i).getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listLHP.get(i).getSisotoida() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listLHP.get(i).getSisothucte() %></td>
<td style="text-align:center; padding:0 15px 0 15px;">
<a href="gdxemlich.jsp?idlhp=<%=listLHP.get(i).getId()%>">Xem lịch</a></td>
<td style="text-align:center; padding:0 15px 0 15px;">
<a href="gddangki.jsp?action=them&&idlhp=<%=listLHP.get(i).getId()%>">Chọn</a></td>
</tr>
<%}
%>
</table>
<%
}else{%>
<h4> Không có lớp học phần nào trống lịch và còn chỗ</h4>
<%} %>
139

## Trang 141

Chương 5. Cài đặt hệ thống
<br/>
<button type="button" name="back" onclick="history.back()">Quay lại</button>
</body>
</html>
Trang gdxemlich.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<title>Xem lich hoc</title>
</head>
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
int idLHP = Integer.parseInt(request.getParameter("idlhp"));
//lay danh sach mon hoc duoc dang ki
ArrayList<Lichhoc> listLH = (new LichhocDAO()).getLHcuaLHP(idLHP);
%>
<body>
<h2> Lịch học </h2>
<table style="border: 1px solid black;border-collapse: collapse;">
<thead><td style="border: 1px solid black; padding:0 15px 0 15px;">T.T</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Tuần</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Thứ</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Kip</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Phòng học</td>
<td style="border: 1px solid black; padding:0 15px 0 15px;">Giảng viên</td>
</thead>
<%
if(listLH != null)
for(int i=0; i<listLH.size(); i++){
%>
<tr>
<td style="text-align:center; padding:0 15px 0 15px;"><%=(i+1) %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listLH.get(i).getTuanhoc().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listLH.get(i).getNgayhoc().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
140

## Trang 142

Chương 5. Cài đặt hệ thống
%=listLH.get(i).getKiphoc().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=listLH.get(i).getPhonghoc().getTen() %></td>
<td style="text-align:center; padding:0 15px 0 15px;"><
%=(listLH.get(i).getGiangvien().getHoten().getHodem()+" "+
listLH.get(i).getGiangvien().getHoten().getTen()) %></td>
</tr>
<%} %>
</table>
<br/>
<button type="button" name="back" onclick="history.back()">Quay lại</button>
</body>
</html>
Trang doluudk.jsp
<%@ page language="java" contentType="text/html; charset=UTF-8"
pageEncoding="UTF-8" import="java.util.*,dao.*,model.*"%>
<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
"http://www.w3.org/TR/html4/loose.dtd">
<html>
<head>
<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
<%
//lay id sinh vien
Thanhvien sv = (Thanhvien)session.getAttribute("sinhvien");
if(sv==null){
response.sendRedirect("dangnhap.jsp?err=timeout");
}
//lay thong tin dang ki va luu
ArrayList<Dangkihoc> listDK =
(ArrayList<Dangkihoc>)session.getAttribute("dangkihoc");
if((new DangkihocDAO()).luuDKcuaSV(listDK)){
%>
<script type="text/javascript">
alert("Đăng kí thành công!");
</script>
<%
response.sendRedirect("gdchinhsv.jsp");
}else{
%>
<script type="text/javascript">
alert("Lỗi đăng kí!");
history.back();
</script>
<%
}
%>
141

## Trang 143

Chương 5. Cài đặt hệ thống
5.2.2 Chức năng nhập điểm
Lớp KihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Hocki;
import model.Kihoc;
import model.Namhoc;
public class KihocDAO extends DAO{
public KihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* Lay danh sach cac hoc ki dang hoc
* @return danh sach ki hoc dang hoc
*/
public ArrayList<Kihoc> getKidanghoc(){
ArrayList<Kihoc> kq=null;
String sql = "{call kiDanghoc()}"; //su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Kihoc>();
Kihoc kh = new Kihoc();
kh.setId(rs.getInt("idkihoc"));
//nam hoc
Namhoc nh = new Namhoc();
nh.setId(rs.getInt("idnamhoc"));
nh.setTen(rs.getString("namhoc"));
kh.setNamhoc(nh);
//hoc ki
Hocki hk = new Hocki();
hk.setId(rs.getInt("idhocki"));
hk.setTen(rs.getString("hocki"));
kh.setHocki(hk);
kq.add(kh);
}
142

## Trang 144

Chương 5. Cài đặt hệ thống
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `kiDanghoc`()
BEGIN
SELECT a.id as idnamhoc, a.ten as namhoc, b.id as idhocki,
b.ten as hocki, c.id as idkihoc
FROM tblnamhoc a, tblhocki b, tblkihoc c
WHERE c.idnamhoc = a.id AND c.idhocki = b.id AND c.danghoc = 1;
END
Lớp MonhocKihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Kihoc;
import model.Monhoc;
import model.MonhocKihoc;
public class MonhocKihocDAO extends DAO{
public MonhocKihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay danh sach cac mon hoc ma giang vien @idGV da dang ki day
* @param idGV: id giang vien
* @param idKihoc: id ki hoc
* @return danh sach monhockihoc
*/
public ArrayList<MonhocKihoc> getMHcuaGV(int idGV, int idKihoc){
ArrayList<MonhocKihoc> kq = null;
String sql = "{call MHmaGVday(?,?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idGV);
cs.setInt(2, idKihoc);
ResultSet rs = cs.executeQuery();
while(rs.next()){
143

## Trang 145

Chương 5. Cài đặt hệ thống
if(kq == null) kq = new ArrayList<MonhocKihoc>();
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(rs.getInt("idmhkh"));
//mon hoc
Monhoc mh = new Monhoc();
mh.setId(rs.getInt("idmh"));
mh.setTen(rs.getString("tenmh"));
mh.setSoTC(rs.getInt("sotc"));
mhkh.setMonhoc(mh);
//ki hoc
Kihoc kh = new Kihoc();
kh.setId(idKihoc);
mhkh.setKihoc(kh);
kq.add(mhkh);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `MHmaGVday`(IN idGV int, IN idKihoc int)
BEGIN
SELECT distinctrow a.id as idmh, a.ten as tenmh, a.sotc, b.id as idmhkh
FROM tblmonhoc a, tblmonhockihoc b, tbllophocphan c, tbllichhoc d
WHERE b.idKihoc = idKihoc AND a.id = b.idmonhoc
AND c.idmonhockihoc = b.id AND d.idlophocphan = c.id
AND d.idgiangvien = idGV;
END
Lớp LophocphanDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Kihoc;
import model.Lophocphan;
import model.Monhoc;
import model.MonhocKihoc;
public class LophocphanDAO extends DAO{
public LophocphanDAO() {
super();
// TODO Auto-generated constructor stub
}
144

## Trang 146

Chương 5. Cài đặt hệ thống
/**
* lay danh sach lop hoc phan ma giang vien @idGV day cua mon hoc @idMHKH
* @param idMHKH id cua monhoc kihoc
* @param idGV id cua giang vien
* @return dang sach lop hoc phan
*/
public ArrayList<Lophocphan> getLHPmaGVday(int idGV, int idMHKH){
ArrayList<Lophocphan> kq = null;
String sql = "{call LHPmaGVday(?,?)}";// su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1, idGV);
cs.setInt(2, idMHKH);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Lophocphan>();
Lophocphan lhp = new Lophocphan();
lhp.setId(rs.getInt("id"));
lhp.setTen(rs.getString("ten"));
lhp.setSisotoida(rs.getInt("sisotoida"));
//monhockihoc
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(idMHKH);
lhp.setMonhocKihoc(mhkh);
kq.add(lhp);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `LHPmaGVday`(IN idGV int, IN idMHKH int)
BEGIN
SELECT distinctrow a.*
FROM tbllophocphan a, tbllichhoc b
WHERE a.idmonhockihoc = idMHKH AND b.idlophocphan = a.id
AND b.idgiangvien = idGV;
END
Lớp DangkihocDAO.java
package dao;
import java.sql.CallableStatement;
145

## Trang 147

Chương 5. Cài đặt hệ thống
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Dangkihoc;
import model.Daudiem;
import model.Hoten;
import model.Ketqua;
import model.Khoa;
import model.Kihoc;
import model.Lophocphan;
import model.Monhoc;
import model.MonhocDaudiem;
import model.MonhocKihoc;
import model.Sinhvien;
import model.SinhvienKhoa;
public class DangkihocDAO extends DAO{
public DangkihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay danh sach diem cua cac sinh vien da dang ki vao lop hoc phan @idLHP
* @param idLHP id cua lop hoc phan
* @return danh sach cac doi tuong dang ki hoc, trong co cac dau diem
*/
public ArrayList<Dangkihoc> getDiemcuaLHP(int idLHP){
ArrayList<Dangkihoc> kq = null;
String sqlDK = "{call DKcuaLHP(?)}";// su dung stored procedure
String sqlDiem = "{call DiemcuaDK(?)}";// su dung stored procedure
LichhocDAO ld = new LichhocDAO();
try{
CallableStatement cs = con.prepareCall(sqlDK);
cs.setInt(1, idLHP);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Dangkihoc>();
Dangkihoc dk = new Dangkihoc();
dk.setId(rs.getInt("id"));
//lop hoc phan
Lophocphan lhp = new Lophocphan();
lhp.setId(idLHP);
dk.setLophocphan(lhp);
//sinhvien
SinhvienKhoa sv = new SinhvienKhoa();
146

## Trang 148

Chương 5. Cài đặt hệ thống
sv.setId(rs.getInt("idsinhvienkhoa"));
dk.setSinhvienKhoa(sv);
//diem
CallableStatement csDiem = con.prepareCall(sqlDiem);
cs.setInt(1, dk.getId());
ResultSet rsDiem = csDiem.executeQuery();
while(rsDiem.next()){
Ketqua diem = new Ketqua();
if(rsDiem.getObject("idkq")==null){//chua co diem
diem.setId(-1);
diem.setDiem(0);
}else{
diem.setId(rsDiem.getInt("idkq"));
diem.setDiem(rsDiem.getFloat("diem"));
}
//monhoc dau diem
MonhocDaudiem mhdd = new MonhocDaudiem();
mhdd.setId(rsDiem.getInt("id"));
mhdd.setTiLe(rsDiem.getFloat("tile"));
//Daudiem
Daudiem dd = new Daudiem();
dd.setId(rsDiem.getInt("iddd"));
dd.setTen(rsDiem.getString("tendd"));
mhdd.setDauDiem(dd);
diem.setDiemTP(mhdd);
dk.getDsDiemTP().add(diem);
}
kq.add(dk);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
/**
* luu hoac cap nhat diem cua cac sinh vien trong lop hoc phan
* @param listDiem danh sach diem cua sinh vien trong lop hoc phan
* @return thanh cong hay co loi
*/
public boolean luuDiemcuaLHP(ArrayList<Dangkihoc> listDiem){
boolean kq = false;
String sqlKiemtra = "SELECT id FROM tblKetqua WHERE iddangkihoc = ?
AND idmonhocdaudiem =?";
String sqlThem = "INSERT INTO tblKetqua(diem, ghichu, iddangkihoc,
idmonhocdaudiem) VALUES(?,?,?,?)";
147

## Trang 149

Chương 5. Cài đặt hệ thống
String sqlSua = "UPDATE tblKetqua SET diem=?, ghichu=? WHERE id=?";
try{
this.con.setAutoCommit(false);
for(Dangkihoc dk:listDiem){
for(Ketqua diem: dk.getDsDiemTP()){
PreparedStatement ps =
con.prepareStatement(sqlKiemtra);
ps.setInt(1, dk.getId());
ps.setInt(2, diem.getDiemTP().getId());
ResultSet rs = ps.executeQuery();
if(rs.next()){// da ton tai, nen chi cap nhat
PreparedStatement psSua =
con.prepareStatement(sqlSua);
psSua.setFloat(1, diem.getDiem());
psSua.setString(2, diem.getGhichu());
psSua.setInt(3, rs.getInt("id"));
psSua.executeUpdate();
}else{// chua ton tai nen them moi
PreparedStatement psThem =
con.prepareStatement(sqlThem);
psThem.setFloat(1, diem.getDiem());
psThem.setString(2, diem.getGhichu());
psThem.setInt(3, dk.getId());
psThem.setInt(4, diem.getDiemTP().getId());
psThem.executeUpdate();
}
}
}
this.con.commit();
kq=true;
}catch(Exception e){
try{
this.con.rollback();
}catch(Exception ex){
kq=false;
ex.printStackTrace();
}
kq=false;
e.printStackTrace();
}finally{
try{
this.con.setAutoCommit(true);
}catch(Exception ex){
kq=false;
ex.printStackTrace();
}
}
148

## Trang 150

Chương 5. Cài đặt hệ thống
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `DKcuaLHP`(IN idLHP int)
BEGIN
SELECT * FROM tbldangkihoc
WHERE idlophocphan = idLHP;
END
CREATE DEFINER=`root`@`localhost` PROCEDURE `DiemcuaDK`(IN idDK int)
BEGIN
SELECT a.id, a.tile, b.id as iddd, b.ten,
(SELECT c.id FROM tblKetqua c
WHERE c.iddangkihoc = idDK AND c.idmonhocdaudiem = a.id) as idkq,
(SELECT c.diem FROM tblKetqua c
WHERE c.iddangkihoc = idDK AND c.idmonhocdaudiem = a.id) as diem
FROM tblmonhocdaudiem a, tbldaudiem b,
tblmonhockihoc e, tbllophocphan f, tbldangkihoc g
WHERE g.id = idDK AND f.id = g.idlophocphan
AND e.id = f.idmonhockihoc AND a.idmonhoc=e.idmonhoc
AND b.id = a.iddaudiem AND a.tile > 0;
END
5.2.3 Chức năng xem thống kê
Lớp KihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Hocki;
import model.Kihoc;
import model.Namhoc;
public class KihocDAO extends DAO{
public KihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay tat ca cac ki da hoc va dang hoc de chon xem thong ke
* @return danh sach cacs doi tuong kihoc
*/
public ArrayList<Kihoc> getTatcaKihoc(){
ArrayList<Kihoc> kq=null;
String sql = "{call tatcaKihoc()}"; //su dung stored procedure
149

## Trang 151

Chương 5. Cài đặt hệ thống
try{
CallableStatement cs = con.prepareCall(sql);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<Kihoc>();
Kihoc kh = new Kihoc();
kh.setId(rs.getInt("idkihoc"));
//nam hoc
Namhoc nh = new Namhoc();
nh.setId(rs.getInt("idnamhoc"));
nh.setTen(rs.getString("namhoc"));
kh.setNamhoc(nh);
//hoc ki
Hocki hk = new Hocki();
hk.setId(rs.getInt("idhocki"));
hk.setTen(rs.getString("hocki"));
kh.setHocki(hk);
kq.add(kh);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `tatcaKihoc`()
BEGIN
SELECT a.id as idnamhoc, a.ten as namhoc, b.id as idhocki,
b.ten as hocki, c.id as idkihoc
FROM tblnamhoc a, tblhocki b, tblkihoc c
WHERE c.idnamhoc = a.id AND c.idhocki = b.id
ORDER BY idnamhoc, idhocki;
END
Lớp TKHoclucDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.TKLoaihocluc;
public class TKHoclucDAO extends DAO{
public TKHoclucDAO() {
super();
150

## Trang 152

Chương 5. Cài đặt hệ thống
// TODO Auto-generated constructor stub
}
/**
* thong ke moi loai hoc luc trong hoc ki @idKihoc
* @param idKihoc id cua ki hoc duoc chon
* @return danh sach doi tuong TKLoaihocluc
*/
public ArrayList<TKLoaihocluc> getTKHocluc(int idKihoc){
ArrayList<TKLoaihocluc> kq = null;
String sql = "{call TKHocluc(?)}"; //su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1,idKihoc);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<TKLoaihocluc>();
TKLoaihocluc tkhl = new TKLoaihocluc();
tkhl.setId(rs.getInt("id"));
tkhl.setTen(rs.getString("ten"));
tkhl.setSoSV(rs.getInt("soluong"));
tkhl.setDiemTB(rs.getFloat("tb"));
kq.add(tkhl);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `TKHocluc`(IN idKihoc int)
BEGIN
-- bang tam tinh diem tung mon hoc cua sinh vien
DROP TEMPORARY TABLE IF EXISTS diemsvmh;
CREATE TEMPORARY TABLE diemsvmh AS
SELECT a.idsinhvienkhoa, e.id as idmonhoc, e.sotc,
SUM(f.tile*b.diem) as tbmon
FROM tbldangkihoc a, tblketqua b, tbllophocphan c,
tblmonhockihoc d, tblmonhoc e, tblmonhocdaudiem f
WHERE d.idkihoc = idKihoc AND c.idmonhockihoc = e.id
AND a.idlophocphan = c.id AND b.iddangkihoc = a.id
AND e.id = d.idmonhoc AND f.idmonhoc =e.id
AND b.idmonhocdaudiem = f.id
GROUP BY a.idsinhvienkhoa, idmonhoc, e.sotc;
151

## Trang 153

Chương 5. Cài đặt hệ thống
-- chuyen diem tu he 10 sang he 4
DROP TEMPORARY TABLE IF EXISTS diemsvmhhe4;
CREATE TEMPORARY TABLE diemsvmhhe4 AS
SELECT *,
(SELECT diem FROM tblDiemhechu
WHERE tbmon >= diemhe10toithieu
AND tbmon < diemhe10toida) as tbmonhe4
FROM diemsvmh;
-- bang tam tinh diem trung binh ca hoc ki cua sinh vien
DROP TEMPORARY TABLE IF EXISTS diemsvhk;
CREATE TEMPORARY TABLE diemsvhk AS
SELECT idsinhvienkhoa, SUM(sotc) as tongtc,
SUM(sotc*tbmonhe4)/SUM(sotc) as tbki
FROM diemsvmhhe4
GROUP BY idsinhvienkhoa;
-- tinh so luong
DROP TEMPORARY TABLE IF EXISTS tksoluong;
CREATE TEMPORARY TABLE tksoluong AS
SELECT a.id, (SELECT COUNT(idsinhvienkhoa) FROM diemsvhk
WHERE tbki>=a.diemtoithieu AND tbki < a.diemtoida) as soluong
FROM tblloaihocluc a;
-- tinh diem trung binh
DROP TEMPORARY TABLE IF EXISTS tkdiemtb;
CREATE TEMPORARY TABLE tkdiemtb AS
SELECT a.id, (SELECT AVG(tbki) FROM diemsvhk
WHERE tbki>=a.diemtoithieu AND tbki < a.diemtoida) as tb
FROM tblloaihocluc a;
-- tlay ket qua day du
SELECT a.*, b.soluong, c.tb
FROM tblloaihocluc a, tksoluong b, tkdiemtb c
WHERE b.id=a.id AND c.id=a.id;
END
Lớp TKSinhvienDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Hoten;
import model.Khoa;
import model.Sinhvien;
import model.TKSinhvien;
152

## Trang 154

Chương 5. Cài đặt hệ thống
public class TKSinhvienDAO extends DAO{
public TKSinhvienDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* thong ke ket qua cua cac sinh vien cos hoc luc @idLoaiHL, trong ki hoc
* @param idLoaiHL id loai hoc luc
* @param idKihoc id ki hoc
* @return danh sach doi tuong TKSinhvien
*/
public ArrayList<TKSinhvien> getTKSVcuaHL(int idLoaiHL, int idKihoc){
ArrayList<TKSinhvien> kq = null;
String sql = "{call TKSVtheoHL(?,?)}"; //su dung stored procedure
try{
CallableStatement cs = con.prepareCall(sql);
cs.setInt(1,idLoaiHL);
cs.setInt(2,idKihoc);
ResultSet rs = cs.executeQuery();
while(rs.next()){
if(kq == null) kq = new ArrayList<TKSinhvien>();
TKSinhvien tksv = new TKSinhvien();
tksv.setId(rs.getInt("idsinhvienkhoa"));
tksv.setDiemTB(rs.getFloat("tbki"));
tksv.setSoTC(rs.getInt("tongtc"));
//khoa-nganh
Khoa k = new Khoa();
k.setTen(rs.getString("tennganh"));
tksv.setKhoa(k);
//sinhvien
Sinhvien sv = new Sinhvien();
sv.setId(rs.getInt("id"));
sv.setMasv(rs.getString("masv"));
//hoten
Hoten ht = new Hoten();
ht.setHodem(rs.getString("hodem"));
ht.setTen(rs.getString("ten"));
sv.setHoten(ht);
tksv.setSinhvien(sv);
kq.add(tksv);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
153

## Trang 155

Chương 5. Cài đặt hệ thống
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `TKSVtheoHL`(IN idLoaiHL int, IN idKihoc
int)
BEGIN
DECLARE minHL float default 0;
DECLARE maxHL float default 0;
SELECT diemtoithieu, diemtoida INTO minHL, maxHL
FROM tblloaihocluc WHERE id = idLoaiHL;
-- bang tam tinh diem tung mon hoc cua sinh vien
DROP TEMPORARY TABLE IF EXISTS diemsvmh;
CREATE TEMPORARY TABLE diemsvmh AS
SELECT a.idsinhvienkhoa, e.id as idmonhoc, e.sotc,
SUM(f.tile*b.diem) as tbmon
FROM tbldangkihoc a, tblketqua b, tbllophocphan c,
tblmonhockihoc d, tblmonhoc e, tblmonhocdaudiem f
WHERE d.idkihoc = idKihoc AND c.idmonhockihoc = e.id
AND a.idlophocphan = c.id AND b.iddangkihoc = a.id
AND e.id = d.idmonhoc AND f.idmonhoc =e.id
AND b.idmonhocdaudiem = f.id
GROUP BY a.idsinhvienkhoa, idmonhoc, e.sotc;
-- chuyen diem tu he 10 sang he 4
DROP TEMPORARY TABLE IF EXISTS diemsvmhhe4;
CREATE TEMPORARY TABLE diemsvmhhe4 AS
SELECT *,
(SELECT diem FROM tblDiemhechu
WHERE tbmon >= diemhe10toithieu
AND tbmon < diemhe10toida) as tbmonhe4
FROM diemsvmh;
-- bang tam tinh diem trung binh ca hoc ki cua sinh vien
DROP TEMPORARY TABLE IF EXISTS diemsvhk;
CREATE TEMPORARY TABLE diemsvhk AS
SELECT idsinhvienkhoa, SUM(sotc) as tongtc,
SUM(sotc*tbmonhe4)/SUM(sotc) as tbki
FROM diemsvmhhe4
GROUP BY idsinhvienkhoa
HAVING ((tbki >= minHL) AND (tbki < maxHL));
-- lay ket qua day du
SELECT a.id, a.hodem, a.ten, b.masv, d.ten as tennganh,
e.idsinhvienkhoa, e.tongtc, e.tbki
FROM tblthanhvien a, tblsinhvien b, tblsinhvienkhoa c,
154

## Trang 156

Chương 5. Cài đặt hệ thống
tblKhoa d, diemsvhk e
WHERE c.id = e.idsinhvienkhoa AND a.id = c.idsinhvien
AND b.idthanhvien = a.id AND d.id= c.idkhoa;
END
Lớp DangkihocDAO.java
package dao;
import java.sql.CallableStatement;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.ArrayList;
import model.Dangkihoc;
import model.Daudiem;
import model.Hoten;
import model.Ketqua;
import model.Khoa;
import model.Kihoc;
import model.Lophocphan;
import model.Monhoc;
import model.MonhocDaudiem;
import model.MonhocKihoc;
import model.Sinhvien;
import model.SinhvienKhoa;
public class DangkihocDAO extends DAO{
public DangkihocDAO() {
super();
// TODO Auto-generated constructor stub
}
/**
* lay diem trung binh cua tat ca cac mon cua sinh vien @idSVK trong hoc ki
* @param idSVK ma sinh vien khoa
* @param idKihoc ma ki hoc
* @return danh sach doi tuong Dangkihoc
*/
public ArrayList<Dangkihoc> getDiemSVtheoHK(int idSVK, int idKihoc){
ArrayList<Dangkihoc> kq = null;
String sqlDK = "{call DKcuaSVtheoKi(?,?)}";// su dung stored procedure
String sqlDiem = "{call DiemcuaDK(?)}";// su dung stored procedure
LichhocDAO ld = new LichhocDAO();
try{
CallableStatement cs = con.prepareCall(sqlDK);
cs.setInt(1, idSVK);
cs.setInt(2, idKihoc);
ResultSet rs = cs.executeQuery();
155

## Trang 157

Chương 5. Cài đặt hệ thống
while(rs.next()){
if(kq == null) kq = new ArrayList<Dangkihoc>();
Dangkihoc dk = new Dangkihoc();
dk.setId(rs.getInt("id"));
//lop hoc phan
Lophocphan lhp = new Lophocphan();
lhp.setId(rs.getInt("idlhp"));
dk.setLophocphan(lhp);
//sinhvienkhoa
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(rs.getInt("idsinhvienkhoa"));
svk.setNienkhoa(rs.getString("nienkhoa"));
//sinhvien
Sinhvien sv = new Sinhvien();
sv.setId(rs.getInt("idsinhvien"));
sv.setMasv(rs.getString("masv"));
//Hoten
Hoten hoten = new Hoten();
hoten.setHodem(rs.getString("hodem"));
hoten.setTen(rs.getString("tensv"));
sv.setHoten(hoten);
svk.setSinhvien(sv);
dk.setSinhvienKhoa(svk);
//diem
CallableStatement csDiem = con.prepareCall(sqlDiem);
cs.setInt(1, dk.getId());
ResultSet rsDiem = csDiem.executeQuery();
while(rsDiem.next()){
Ketqua diem = new Ketqua();
if(rsDiem.getObject("idkq")==null){//chua co diem
diem.setId(-1);
diem.setDiem(0);
}else{
diem.setId(rsDiem.getInt("idkq"));
diem.setDiem(rsDiem.getFloat("diem"));
}
//monhoc dau diem
MonhocDaudiem mhdd = new MonhocDaudiem();
mhdd.setId(rsDiem.getInt("id"));
mhdd.setTiLe(rsDiem.getFloat("tile"));
//Daudiem
Daudiem dd = new Daudiem();
dd.setId(rsDiem.getInt("iddd"));
dd.setTen(rsDiem.getString("tendd"));
mhdd.setDauDiem(dd);
diem.setDiemTP(mhdd);
156

## Trang 158

Chương 5. Cài đặt hệ thống
dk.getDsDiemTP().add(diem);
}
kq.add(dk);
}
}catch(Exception e){
e.printStackTrace();
kq = null;
}
return kq;
}
}
CREATE DEFINER=`root`@`localhost` PROCEDURE `DKcuaSVtheoKi`(IN idSVK int, IN idKihoc
int)
BEGIN
SELECT a.*, c.id as idmhkh, d.id as idmh, d.ten as tenmh, d.sotc,
b.id as idlhp, b.ten as tenlhp, e.idkhoa,
e.nienkhoa, e.idsinhvien, f.masv, g.hodem, g.ten as tensv
FROM tbldangkihoc a, tbllophocphan b, tblmonhockihoc c,
tblmonhoc d, tblsinhvienkhoa e, tblsinhvien f, tblthanhvien g,
tblkhoa h
WHERE a.idsinhvienkhoa = idSVK AND b.id = a.idlophocphan
AND c.id = b.idmonhockihoc AND c.idkihoc = idKihoc
AND d.id = c.idmonhoc AND e.id=a.idsinhvienkhoa
AND f.idthanhvien = e.idsinhvien AND g.id=e.idsinhvien
AND h.id = e.idkhoa;
END
CREATE DEFINER=`root`@`localhost` PROCEDURE `DiemcuaDK`(IN idDK int)
BEGIN
SELECT a.id, a.tile, b.id as iddd, b.ten,
(SELECT c.id FROM tblKetqua c
WHERE c.iddangkihoc = idDK AND c.idmonhocdaudiem = a.id) as idkq,
(SELECT c.diem FROM tblKetqua c
WHERE c.iddangkihoc = idDK AND c.idmonhocdaudiem = a.id) as diem
FROM tblmonhocdaudiem a, tbldaudiem b,
tblmonhockihoc e, tbllophocphan f, tbldangkihoc g
WHERE g.id = idDK AND f.id = g.idlophocphan
AND e.id = f.idmonhockihoc AND a.idmonhoc=e.idmonhoc
AND b.id = a.iddaudiem AND a.tile > 0;
END
5.3 KIỂM THỬ ĐƠN VỊ
Nội dung phần này sẽ trình bày kế hoạch kiểm thử đơn vị, các ca kiểm thử đơn vị cho lớp
DangkihocDAO. Kế hoạch kiểm thử và các ca kiểm thử cho các lớp DAO còn lại coi như là bài
tập cho người đọc.
157

## Trang 159

Chương 5. Cài đặt hệ thống
5.3.Xây dựng bộ test case cho kiểm thử đơn vị
Bộ test case cho kiểm thử đơn vị được xây dựng theo bảng sau:
Chức năng/
TT Lớp điều khiển Phương thức Trường hợp test
use case
SV đã đăng kí 1 LHP
SV đã đăng kí >1 LHP
Kì học tồn tại, SV không tồn tại
Kì học không tồn tại, SV tồn tại
getDKcuaSV()
Kì học không tồn tại, SV không
tồn tại.
SV có đăng kí ở kì học khác,
không có đăng kí ở kì học này
ĐK 1 LHP, chưa có ĐK cũ
ĐK >1 LHP, chưa có ĐK cũ
ĐK 1 LHP, cùng môn học với
DangkihocDAO
ĐK cũ, ĐK cũ cũng chỉ có 1
LHP
1 Đăng kí học ĐK 1 LHP, khác môn học với
ĐK cũ, ĐK cũ cũng chỉ có 1
luuDKcuaSV() LHP
ĐK >1 LHP, ĐK cũ có ít LHP
hơn
ĐK >1 LHP, ĐK cũ có nhiều
LHP hơn
ĐK mới trùng hoàn toàn với ĐK
cũ
ĐK mới không có LHP nào
KihocDAO ... ...
MonhocKihocDAO ... ...
LophocphanDAO ... ...
LichhocDAO ... ...
2 Nhập điểm ... ... ...
3 Thống kê học ... ... ...
158

## Trang 160

Chương 5. Cài đặt hệ thống
lực
...
5.3.2 Cài đặt kiểm thử đơn vị
Việc thực hiện test đơn vị sẽ sử dụng Junit. Ngoại trừ các class interface, các class còn lại cần
được thực hiện unit test. Mục tiêu của unit test là để đảm bảo từng unit (method, class) thực hiện
đúng như trong thiết kế.
Quy trình tiến hành các bước như sau:
• Bước 1: Với mỗi method/class, xây dựng test cases với lưu ý lựa chọn các input sao cho
đạt mức phủ cấp 2 (phủ hết các nhánh trong source code), expected output thì cần căn cứ
vào thiết kế, đặc tả để xác định, không căn cứ vào source code.
• Bước 2: Viết script Junit
◦ Với mỗi test cases, khai báo biến để lưu input/expected result
◦ Gọi method cần test với test input ở trên.
◦ Kiểm tra kết quả thực method với expected output
◦ Kiểm tra DB xem đã thay đổi như mong muốn chưa?
• Bước 3: Báo cáo kết quả test, số lượng pass/false và mô tả chi tiết trường hợp false.
Lưu ý là cần thực hiện chuẩn bị môi trường (kết nối DB, dữ liệu mẫu) và cần Rollback sau khi
thực hiện test để đảm bảo việc thực hiện các test cases khác, và sau này test lại sẽ không bi lỗi. .
Lớp TestDangkihocDAO.java
package unittest;
import java.util.ArrayList;
import junit.framework.Assert;
import model.Dangkihoc;
import model.Kihoc;
import model.Lophocphan;
import model.MonhocKihoc;
import model.SinhvienKhoa;
import org.junit.Test;
import dao.DAO;
import dao.DangkihocDAO;
public class TestDangkihocDAO {
DangkihocDAO dkhdao = new DangkihocDAO();
@Test
159

## Trang 161

Chương 5. Cài đặt hệ thống
public void getDKcuaSV_testChuan1(){
// sinh vien da dang ki dung 1 LHP
int idSVK = 2;
int idKihoc = 4;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNotNull(listDK);
Assert.assertEquals(1, listDK.size());
Assert.assertEquals(idSVK, listDK.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(idKihoc,
listDK.get(0).getLophocphan().getMonhocKihoc().getKihoc().getId());
}
@Test
public void getDKcuaSV_testChuan2(){
// sinh vien dang ki nhieu hon 1 LHP
int idSVK = 1;
int idKihoc = 4;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNotNull(listDK);
Assert.assertEquals(3, listDK.size());
for(int i=0; i<listDK.size(); i++){
Assert.assertEquals(idSVK,
listDK.get(i).getSinhvienKhoa().getId());
Assert.assertEquals(idKihoc,
listDK.get(i).getLophocphan().getMonhocKihoc().getKihoc().getId());
}
}
@Test
public void getDKcuaSV_testNgoaile1(){
//ki hoc ton tai, SV khong ton tai
int idSVK = 1000;
int idKihoc = 4;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNull(listDK);
}
@Test
public void getDKcuaSV_testNgoaile2(){
//ki hoc khong ton tai, SV ton tai
int idSVK = 1;
int idKihoc = 1000;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNull(listDK);
}
@Test
160

## Trang 162

Chương 5. Cài đặt hệ thống
public void getDKcuaSV_testNgoaile3(){
//ki hoc khong ton tai, SV khong ton tai
int idSVK = 1000;
int idKihoc = 1000;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNull(listDK);
}
@Test
public void getDKcuaSV_testNgoaile4(){
//SV co dang ki o ki hoc khac, khong co dang ki o ki hoc nay
int idSVK = 1;
int idKihoc = 5;
ArrayList<Dangkihoc> listDK = dkhdao.getDKcuaSV(idSVK, idKihoc);
Assert.assertNull(listDK);
}
@Test
public void luuDKcuaSV_testChuan1(){
//dang ki 1LHP, chua co dang ki cu
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(3);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(1);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(3);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
listDK.add(dk);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(1, listDKnew.size());
161

## Trang 163

Chương 5. Cài đặt hệ thống
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testChuan2(){
//dang ki nhieu LHP, chua co dang ki cu
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(3);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(1);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(3);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
listDK.add(dk);
//tao dang ki hoc thu hai
MonhocKihoc mhkh2 = new MonhocKihoc();
mhkh2.setId(2);
mhkh2.setKihoc(kh);
Lophocphan lhp2 = new Lophocphan();
lhp2.setId(9);
lhp2.setMonhocKihoc(mhkh2);
Dangkihoc dk2 = new Dangkihoc();
dk2.setSinhvienKhoa(svk);
dk2.setLophocphan(lhp2);
listDK.add(dk2);
162

## Trang 164

Chương 5. Cài đặt hệ thống
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(2, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
Assert.assertEquals(svk.getId(),
listDKnew.get(1).getSinhvienKhoa().getId());
Assert.assertEquals(lhp2.getId(),
listDKnew.get(1).getLophocphan().getId());
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testChuan3(){
// dang ki 1LHP, cung MH voi dang ki cu, dang ki cu cung chi co 1LHP
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(2);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(4);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(27);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
163

## Trang 165

Chương 5. Cài đặt hệ thống
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
listDK.add(dk);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(1, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testChuan4(){
// dang ki 1LHP, khac MH voi dang ki cu, dang ki cu cung chi co 1LHP
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(2);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(2);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(10);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
164

## Trang 166

Chương 5. Cài đặt hệ thống
dk.setLophocphan(lhp);
listDK.add(dk);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(1, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testChuan5(){
// dang ki > 1LHP, dang ki cu it LHP hon
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(2);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(1);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(3);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
165

## Trang 167

Chương 5. Cài đặt hệ thống
listDK.add(dk);
//tao dang ki hoc thu hai
MonhocKihoc mhkh2 = new MonhocKihoc();
mhkh2.setId(2);
mhkh2.setKihoc(kh);
Lophocphan lhp2 = new Lophocphan();
lhp2.setId(9);
lhp2.setMonhocKihoc(mhkh2);
Dangkihoc dk2 = new Dangkihoc();
dk2.setSinhvienKhoa(svk);
dk2.setLophocphan(lhp2);
listDK.add(dk2);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(2, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
Assert.assertEquals(svk.getId(),
listDKnew.get(1).getSinhvienKhoa().getId());
Assert.assertEquals(lhp2.getId(),
listDKnew.get(1).getLophocphan().getId());
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testChuan6(){
// dang ki > 1LHP, dang ki cu nhieu LHP hon
166

## Trang 168

Chương 5. Cài đặt hệ thống
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(1);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(1);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(3);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
listDK.add(dk);
//tao dang ki hoc thu hai
MonhocKihoc mhkh2 = new MonhocKihoc();
mhkh2.setId(2);
mhkh2.setKihoc(kh);
Lophocphan lhp2 = new Lophocphan();
lhp2.setId(9);
lhp2.setMonhocKihoc(mhkh2);
Dangkihoc dk2 = new Dangkihoc();
dk2.setSinhvienKhoa(svk);
dk2.setLophocphan(lhp2);
listDK.add(dk2);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(2, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
Assert.assertEquals(svk.getId(),
listDKnew.get(1).getSinhvienKhoa().getId());
Assert.assertEquals(lhp2.getId(),
listDKnew.get(1).getLophocphan().getId());
167

## Trang 169

Chương 5. Cài đặt hệ thống
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testNgoaile1(){
//dang ki moi trung hoan toan voi dang ki cu
ArrayList<Dangkihoc> listDK = new ArrayList<Dangkihoc>();
//tao dang ki hoc thu nhat
SinhvienKhoa svk = new SinhvienKhoa();
svk.setId(2);
Kihoc kh = new Kihoc();
kh.setId(4);
MonhocKihoc mhkh = new MonhocKihoc();
mhkh.setId(4);
mhkh.setKihoc(kh);
Lophocphan lhp = new Lophocphan();
lhp.setId(28);
lhp.setMonhocKihoc(mhkh);
Dangkihoc dk = new Dangkihoc();
dk.setSinhvienKhoa(svk);
dk.setLophocphan(lhp);
listDK.add(dk);
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertTrue(ok);
//lay ra kiem tra
ArrayList<Dangkihoc> listDKnew =
dkhdao.getDKcuaSV(svk.getId(), kh.getId());
Assert.assertNotNull(listDKnew);
Assert.assertEquals(1, listDKnew.size());
Assert.assertEquals(svk.getId(),
listDKnew.get(0).getSinhvienKhoa().getId());
Assert.assertEquals(lhp.getId(),
listDKnew.get(0).getLophocphan().getId());
}catch(Exception e){
168

## Trang 170

Chương 5. Cài đặt hệ thống
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
@Test
public void luuDKcuaSV_testNgoaile2(){
//dang ki moi khong co LHP nao
ArrayList<Dangkihoc> listDK = null;
try{
DAO.con.setAutoCommit(false);
boolean ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertFalse(ok);
//test 2
listDK = new ArrayList<Dangkihoc>();
ok = dkhdao.luuDKcuaSV(listDK);
Assert.assertFalse(ok);
}catch(Exception e){
e.printStackTrace();
}finally{
try{
DAO.con.rollback();
DAO.con.setAutoCommit(true);
}catch(Exception ex){
ex.printStackTrace();
}
}
}
}
5.4 CÂU HỎI ÔN TẬP
1. Hoàn thiện các phần giao diện cho 2 modul còn lại
2. Bổ sung các modul chức năng khác vào hệ thống
169
