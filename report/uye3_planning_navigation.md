# Üye 3 – Planlama ve Navigasyon

## 1. Planlama ve Navigasyon için Paket Seçimi

Kayıtlı harita üzerinde otonom navigasyon için **Nav2** navigasyon yığını seçilmiştir. Üye 2'nin lokalizasyon için kullandığı AMCL ve Map Server da Nav2'nin bileşenleridir. Planlama için aynı yığının kullanılması; lifecycle yönetiminin, TF kurallarının ve parametre dosyası yapısının tüm sistemde tutarlı kalmasını sağlar.

**Global planner – NavFn:** NavFn, robottan hedefe giden yolu global costmap üzerinde dalga yayılımı (Dijkstra) yöntemiyle hesaplar. Robot yerinde dönebilen diferansiyel sürüşlü bir platform olduğundan, Smac Hybrid-A* veya Lattice gibi kinematik kısıtlı planlayıcılara ihtiyaç duyulmamıştır. Inflation katmanı, yolun duvarlardan uzak tutulmasını sağlar. Planlayıcı `use_astar: false`, `tolerance: 0.5` ve `allow_unknown: true` ayarlarıyla kullanılmıştır.

**Local planner – DWB:** DWB, doğrusal ve açısal hız çiftlerini örnekler, kısa yörüngeleri (1.7 s) simüle eder, bunları critic fonksiyonlarıyla puanlar ve en iyi yörüngeyi uygular. Yeni algılanan bir engelin yanından geçmek için global yoldan sapabildiği ve critic'leri tek tek açıklanabildiği için seçilmiştir. Regulated Pure Pursuit, yalnızca global yolu takip ettiği ve engel karşısında yavaşlayıp durduğu için tercih edilmemiştir. ROS 2 Lyrical'ın varsayılan controller'ı olan MPPI ise parametre sayısının fazla olması ve Gazebo ile RViz aynı bilgisayarda çalışırken CPU yükünü artırması nedeniyle tercih edilmemiştir.

| Bileşen | Seçilen | Değerlendirilen alternatifler | Gerekçe |
|---|---|---|---|
| Global planner | NavFn | Smac 2D, Smac Hybrid-A*, Theta* | Diferansiyel sürüş; kinematik kısıt gerekmez; 12 × 8 m'lik haritada basit ve hızlı. |
| Local planner | DWB | Regulated Pure Pursuit, MPPI | Yeni engellerden yerel olarak kaçabilir; footprint tabanlı çarpışma kontrolü; MPPI'ye göre düşük CPU yükü. |

## 2. Sistem Genel Bakışı

Sistemin tamamı ekip paketinden tek bir komutla başlatılır:

```bash
ros2 launch robot_simulation navigation.launch.py
```

Launch dosyası; Gazebo ve robotu (Üye 1), Map Server ve AMCL'i kendi lifecycle manager'ı ile (Üye 2), Nav2 navigasyon sunucularını ayrı bir `lifecycle_manager_navigation` ile ve RViz2'yi `navigation.rviz` konfigürasyonu ile başlatır. Nav2, global costmap etkinleştirildiğinde AMCL'in `map → odom` dönüşümünü yayınlamış olması için 8 s gecikmeyle başlatılır.

Navigasyon veri akışı şöyledir:

- `/scan`; AMCL, global costmap, local costmap ve collision monitor tarafından kullanılır.
- `/map`; AMCL ve global costmap'in static katmanı tarafından kullanılır.
- `planner_server` (NavFn), global planı `/plan` üzerinden yayınlar.
- `controller_server` (DWB), seçilen yörüngeyi `/local_plan`, hız komutunu `/cmd_vel_nav` üzerinden yayınlar.
- Hız komutu `velocity_smoother` ve `collision_monitor`'den geçerek Gazebo'ya `/cmd_vel` (`geometry_msgs/msg/Twist`) olarak ulaşır.

TF ağacı `map → odom → base_footprint → base_link → sensör çerçeveleri` şeklindedir. `map → odom` dönüşümünü AMCL (10 Hz), `odom → base_footprint` dönüşümünü Gazebo DiffDrive eklentisi (20 Hz), robot çerçevelerini ise `robot_state_publisher` yayınlar. Tüm düğümler simülasyon zamanını kullanır (`use_sim_time: true`).

**Şekil 1. TF ağacı.**

![TF ağacı](../test_results/final_project/tf_tree.png)

**Şekil 2. Navigasyon veri akışı (rqt_graph, filtrelenmiş).**

![rqt_graph navigasyon](../test_results/final_project/rqt_graph_navigation.png)

**Şekil 3. Tüm düğüm ve topic grafiği (rqt_graph).**

![rqt_graph](../test_results/final_project/rqt_graph.png)

## 3. Konfigürasyon

Tüm navigasyon parametreleri `robot_simulation/config/nav2_params.yaml` dosyasında tutulmaktadır. Dosya, Nav2 Lyrical örnek parametre dosyasından türetilmiş ve robota göre uyarlanmıştır. Lokalizasyon Üye 2 tarafından yapılandırıldığı ve costmap filtreleri kullanılmadığı için `amcl`, `map_server`, `map_saver` ve costmap filtre bölümleri çıkarılmıştır. Üye 1'in hazırladığı local costmap konfigürasyonu değiştirilmeden entegre edilmiştir.

### 3.1 Controller (DWB)

Lyrical örnek dosyası DWB parametrelerini içermemektedir. DWB'nin hız ve ivme limitleri kaynak kodda 0.0 olarak tanımlıdır ve kullanıcı tarafından ayarlanmaları zorunludur. Bu nedenle "Varsayılan" sütununda, DWB kullanan son Nav2 örnek dosyasındaki (Humble) değerler verilmiştir.

| Parametre | Varsayılan | Ayarlanan | Gerekçe |
|---|---:|---:|---|
| `plugin` | MPPI | DWB | Bkz. Bölüm 1. |
| `max_vel_x` | 0.26 m/s | 0.40 m/s | DiffDrive limitinin (0.50 m/s) güvenlik payı bırakılarak altında. |
| `max_vel_theta` | 1.0 rad/s | 0.80 rad/s | DiffDrive limitinin (1.0 rad/s) altında; dönüşte tekerlek kaymasını azaltır. |
| `acc_lim_x` / `decel_lim_x` | 2.5 / −2.5 m/s² | 1.0 / −1.0 m/s² | 5 kg'lık, 0.10 m tekerlekli robotta tekerlek kaymasını önler. |
| `acc_lim_theta` / `decel_lim_theta` | 3.2 / −3.2 rad/s² | 2.0 / −2.0 rad/s² | Dönüş için aynı gerekçe. |
| Engel critic'i | `BaseObstacle` | `ObstacleFootprint` | Robot dikdörtgendir (0.85 × 0.68 m); çarpışma kontrolü merkez noktası yerine tüm footprint ile yapılmalıdır. |
| `enable_stamped_cmd_vel` | `true` | `false` | Gazebo köprüsü `geometry_msgs/msg/Twist` bekler. Hız komutu yayınlayan tüm sunucularda uygulanmıştır. |

### 3.2 Velocity Smoother

| Parametre | Varsayılan | Ayarlanan | Gerekçe |
|---|---:|---:|---|
| `max_velocity` | [0.5, 0, 2.0] | [0.40, 0, 0.80] | DWB limitleriyle tutarlı. |
| `min_velocity` | [−0.5, 0, −2.0] | [−0.20, 0, −0.80] | Geri hareket yalnızca backup recovery tarafından kullanılır. |
| `max_accel` | [3.0, 0, 3.5] | [1.0, 0, 2.0] | DWB limitleriyle tutarlı. |
| `max_decel` | [−3.0, 0, −3.5] | [−1.0, 0, −2.0] | DWB limitleriyle tutarlı. |

### 3.3 Global Costmap

| Parametre | Varsayılan | Ayarlanan | Gerekçe |
|---|---:|---:|---|
| Robot şekli | `robot_radius: 0.22` | Footprint poligonu + 0.02 m padding | Local costmap ile aynı dikdörtgen footprint (Üye 1). |
| `inflation_radius` | 0.70 m | 0.60 m | Local costmap ile tutarlı; 0.70 m, 1.8 m'lik kapı geçişlerini gereksiz yere daraltıyordu. |
| `obstacle_max_range` | 2.5 m | 4.0 m | Yeni engeller global plana daha erken girer. |
| `raytrace_max_range` | 3.0 m | 5.0 m | Kaldırılan engeller daha geniş bir alanda temizlenir. |
| `obstacle_min_range`, `raytrace_min_range` | 0.0 m | 0.12 m | LiDAR'ın minimum menzili. |
| `scan.max_obstacle_height` | 0.0 m | 1.5 m | LiDAR noktaları yerden yaklaşık 0.3 m yüksekliktedir; 0.0 m değerinde tüm noktalar eleniyordu (Bölüm 7.7). |
| `scan.inf_is_valid` | `false` | `true` | Sonsuz (inf) LiDAR ölçümleri de costmap'i temizler. |

### 3.4 Diğer Sunucular

| Parametre | Varsayılan | Ayarlanan | Gerekçe |
|---|---:|---:|---|
| `bt_navigator.wait_for_service_timeout` | 1000 ms | 10000 ms | Gazebo, RViz ve Nav2 birlikte başlatılırken servisler 1 s (sonra 5 s) içinde hazır olmuyordu. |
| `collision_monitor` footprint | `footprint_topic` | Sabit `points` | Lyrical'da dinamik footprint aboneliği yeniden yapılandırmada hata veriyordu (Bölüm 7.5). |
| `lifecycle_manager_navigation` | – | 11 Nav2 düğümü | Lyrical'ın `navigation_launch.py` dosyası kendi lifecycle manager'ını başlatmaz (Bölüm 7.1). |
| `amcl.set_initial_pose` (Üye 2 ile) | `false` | `true`, (0, 0, 0) | Robot her zaman harita orijininde doğar; Nav2 elle poz verilmeden etkinleşir. |

Şu değerler korunmuştur: `controller_frequency` 20 Hz, `xy_goal_tolerance` 0.25 m, `yaw_goal_tolerance` 0.25 rad, progress checker 0.5 m / 10 s, DWB `sim_time` 1.7 s.

## 4. Planların ve Costmap'lerin Görselleştirilmesi

`robot_simulation/rviz/navigation.rviz` konfigürasyonu launch dosyası tarafından otomatik olarak yüklenir. Global plan kalın sarı, local plan kalın yeşil çizgiyle gösterilir. Global costmap yarı saydam (alpha 0.3), local costmap daha opak (alpha 0.7) çizilir. Kullanılmayan özelliklere ait display'ler (speed filter maskesi, downsampled costmap) kaldırılmıştır.

| Görselleştirme | Topic | Çerçeve | Ölçülen frekans | Ayar |
|---|---|---|---:|---|
| Global plan | `/plan` | `map` | 0.98 Hz | Behavior tree 1 Hz'de yeniden planlar |
| Local plan | `/local_plan` | `odom` | 20.0 Hz | `controller_frequency: 20.0` |
| Global costmap | `/global_costmap/costmap` | `map` | ~1 Hz | `publish_frequency: 1.0` |
| Local costmap | `/local_costmap/costmap` | `odom` | ~2 Hz | `publish_frequency: 2.0` |

Global plan, global costmap (statik harita, LiDAR engelleri ve inflation) üzerinde rotanın tamamını kapsar. Local plan ise DWB'nin, robotla birlikte hareket eden 5 × 5 m'lik local costmap üzerinde seçtiği yörüngedir.

**Şekil 4. Global costmap ve global plan.**

![Global plan ve global costmap](../test_results/final_project/navigation/09_global_plan_ve_costmap.png)

**Şekil 5. Local costmap ve local plan.**

![Local plan ve local costmap](../test_results/final_project/navigation/10_local_plan_ve_costmap.png)

**Şekil 6. Global plan, local plan, global costmap ve local costmap birlikte.**

![Dört görselleştirme birlikte](../test_results/final_project/navigation/11_dort_gorsellestirme_birlikte.png)

**Şekil 7. Ölçülen topic frekansları.**

![Topic frekansları](../test_results/final_project/navigation/12_topic_frekanslari.png)

## 5. Sıralı Hedef Navigasyonu

`robot_behavior/goal_sender.py` düğümü, `nav2_simple_commander` kullanarak hedefleri `bt_navigator`'ın `/navigate_to_pose` action'ına gönderir. Hedefler art arda gönderilir; kalan mesafe, geçen süre ve recovery sayısı loglanır ve 120 s içinde ulaşılamayan hedef iptal edilir.

```bash
ros2 run robot_behavior goal_sender --ros-args -p use_sim_time:=true
```

Hedefler, kayıtlı harita üzerinde en yakın engele olan uzaklık hesaplanarak seçilmiştir. Robotun köşe yarıçapı (merkezden padding dahil footprint köşesine) yaklaşık 0.59 m olduğundan, yerinde dönüşe izin vermek için tüm hedefler engellerden 1 m'den daha uzağa yerleştirilmiştir.

| Hedef | Konum (map) | Yaw | Engele uzaklık | Yer | Sonuç | Recovery |
|---|---|---:|---:|---|---|---:|
| G1 | (0.3, 3.0) | 90° | 1.20 m | Kuzeybatı oda | Başarılı | 0 |
| G2 | (7.2, 1.6) | 90° | 1.14 m | Kuzeydoğu oda | Başarılı | 1 |
| G3 | (9.0, 0.0) | 180° | 1.03 m | Koridorun doğu ucu | Başarılı | 0 |
| G4 | (0.0, 0.0) | 0° | 1.00 m | Başlangıç noktası | Başarılı | 0 |

Dört hedefe de ulaşılmıştır; her biri yaklaşık 12–30 s sürmüştür. G2 sırasındaki tek recovery, local costmap temizlemesidir: dar bir geçişte 0.25 s boyunca geçerli yörünge bulunamamış, costmap temizlenmiş ve robot spin ya da backup gerekmeden devam etmiştir. `Failed to make progress` durumu oluşmamıştır.

**Şekil 8. G1'e navigasyon.**

![G1](../test_results/final_project/navigation/01_g1_yolda.png)

**Şekil 9. Koridor üzerinden G2'ye navigasyon.**

![G2](../test_results/final_project/navigation/02_g2_yolda.png)

**Şekil 10. G2'den G3'e navigasyon.**

![G3](../test_results/final_project/navigation/03_g3_yolda.png)

**Şekil 11. Dört hedefin özeti.**

![Özet](../test_results/final_project/navigation/04_ozet.png)

## 6. Yeni Engelden Kaçış

`worlds/final_test_obstacle.sdf` engel modeli (0.60 × 0.65 × 0.70 m, Üye 1 tarafından hazırlanmıştır) haritalamadan sonra ortama eklenmiştir. Bu nedenle kayıtlı haritada yer almaz ve yalnızca LiDAR ile algılanabilir. Engel, başlangıç noktasından koridorun doğu ucuna giden yolun tam üzerine, map (3.0, 0.0) / Gazebo (−1.8, 0.0) konumuna yerleştirilmiştir. Koridordaki ilk aday konum, engelin yanlarında kalan boşluklar robottan dar olduğu için kullanılmamıştır.

```bash
ros2 run ros_gz_sim create -world final_world \
  -file $(ros2 pkg prefix robot_simulation)/share/robot_simulation/worlds/final_test_obstacle.sdf \
  -name new_obstacle -x -1.8 -y 0.0 -z 0.0
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose \
  "{pose: {header: {frame_id: map}, pose: {position: {x: 9.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

Her iki costmap'in engel katmanı engeli `/scan` verisinden işaretler. Local costmap'te DWB'nin `ObstacleFootprint` critic'i engelle kesişen tüm yörüngeleri geçersiz sayar ve engelin yanından geçen yörüngeyi seçer. Engel global costmap'te de işaretlendiği için NavFn her yeniden planlama döngüsünde engelin etrafından yeni bir yol hesaplar. Robot önce engelin kuzey tarafına yönelmiş; LiDAR engeli ve yakınındaki duvarı daha ayrıntılı algıladıkça global plan güney tarafa geçmiş ve robot engeli güneyden dolaşmıştır. Hedefe ulaşılmış (`SUCCEEDED`), `Failed to make progress` durumu oluşmamıştır.

**Şekil 12. Engel eklenmeden önce: global plan başlangıç noktasından koridorun doğu ucuna düz bir hat izliyor.**

![Engelden önce](../test_results/final_project/navigation/06_engelden_once.png)

**Şekil 13. Yeni engel costmap'lerde işaretlenmiş, ancak kayıtlı haritada yer almıyor.**

![Engel costmap'te](../test_results/final_project/navigation/06_engel_costmapte.png)

**Şekil 14. Engelden kaçış: planlar engelin kuzey tarafından güney tarafına geçiyor.**

![Kaçış 1](../test_results/final_project/navigation/07_engelden_kacis.png)
![Kaçış 2](../test_results/final_project/navigation/07_engelden_kacis_2.png)
![Kaçış 3](../test_results/final_project/navigation/07_engelden_kacis_3.png)
![Kaçış 4](../test_results/final_project/navigation/07_engelden_kacis_4.png)

**Şekil 15. Engel geçildikten sonra hedefe ulaşılması.**

![Hedefe ulaşıldı](../test_results/final_project/navigation/08_engel_sonrasi_hedef.png)

## 7. Karşılaşılan Problemler ve Çözümler

**7.1 Nav2 düğümleri unconfigured durumda kalıyordu.** Lyrical sürümündeki `nav2_bringup/navigation_launch.py` dosyası bir lifecycle manager başlatmamaktadır. `navigation.launch.py` dosyasına 11 navigasyon sunucusunu yöneten bir `lifecycle_manager_navigation` düğümü eklenmiştir.

**7.2 Robot hareket etmiyordu.** Lyrical varsayılan olarak `TwistStamped` yayınlarken Gazebo köprüsü `Twist` beklemektedir. Başlangıçta atlanan `following_server` dahil olmak üzere, hız komutu yayınlayan tüm sunucularda `enable_stamped_cmd_vel: false` ayarlanmıştır.

**7.3 Başlatma sonrasında hedefler reddediliyordu.** `bt_navigator`, behavior tree'nin kullandığı servisleri bekler. Gazebo, RViz ve Nav2 birlikte başlatılırken servisler 1 s, daha sonra 5 s içinde hazır olmamış ve `bt_navigator` etkinleştirilememiştir. Bekleme süresi 10 s'ye çıkarılmıştır. Ayrıca art arda yapılan çok sayıda yeniden başlatmadan sonra arkada kalan süreçler ve Fast DDS'in eski paylaşımlı bellek dosyaları düğüm keşfini bozmuştur; tüm süreçlerin sonlandırılması ve bu dosyaların silinmesiyle sorun çözülmüştür.

**7.4 Dönüşlerde odometri kayması.** Dönüş sırasında LiDAR noktaları RViz'de dağılmış ve AMCL robotun konumunu kaybetmiştir. `/odom` ile Gazebo'daki gerçek konumun karşılaştırılması yaklaşık 100° ve 0.7 m hata göstermiştir. İki sabit küre caster'ın sürtünmesi robotu frenlemiş ve tekerlek kaymasına yol açmıştır. Caster sürtünmesinin sıfırlanmasıyla (`mu1 = mu2 = 0`, Üye 1'in onayıyla) sorun çözülmüştür. Sonraki bir testte AMCL hatası yaklaşık 3 cm, odometri hatası yaklaşık 15 cm olarak ölçülmüştür.

| Kaynak | x (m) | y (m) | Yaw | Hata |
|---|---:|---:|---:|---:|
| Gazebo (gerçek konum) | 0.418 | 2.859 | 102° | – |
| AMCL | 0.419 | 2.826 | 108° | ~3 cm |
| Odometri | 0.548 | 2.926 | 99.8° | ~15 cm |

**7.5 Collision monitor yeniden başlatılamıyordu.** Lifecycle sıfırlamasından sonra `collision_monitor`, dinamik footprint aboneliği nedeniyle `parameter 'FootprintApproach.points' is not initialized` hatası vermiştir. Sabit bir footprint poligonu (footprint + 0.02 m padding) tanımlanmıştır.

**7.6 Robot dar bir hedef noktasında sıkışıyordu.** Bazı çalıştırmalarda robot, ilk G2 konumundan (8.2, 2.0) ayrılırken 10–20 s hareketsiz kalmıştır. Bu konum bir engele yalnızca 0.73 m uzaklıktaydı; robotun köşe yarıçapı ise yaklaşık 0.59 m'dir. DWB geri gidemediği için (`min_vel_x: 0`) robot, backup recovery onu kurtarana kadar ne dönebilmiş ne de ileri gidebilmiştir. Dönüşü de ilerleme sayan bir progress checker denenmiş, sonuç vermediği için geri alınmıştır. G2, en yakın engele 1.14 m uzaklıktaki (7.2, 1.6) konumuna taşınmıştır.

**7.7 Global costmap yeni engelleri işaretlemiyordu.** İlk engel testlerinde global plan engelin içinden geçmiş, DWB robotu engele doğru sürmüş ve hedef iptal edilmiştir (`Controller patience exceeded`). Engelin bulunduğu noktada local costmap maliyeti 254 (lethal), global costmap maliyeti ise 0 olarak ölçülmüş ve global engel katmanında hiç lethal hücre bulunmamıştır. `scan.max_obstacle_height` parametresi global costmap'te 0.0, local costmap'te 1.5 idi. LiDAR noktaları yerden yaklaşık 0.3 m yükseklikte olduğundan tümü eleniyordu. Değer 1.5 m yapıldıktan sonra global plan engelin etrafından dolaşmıştır.

## 8. Sınırlamalar

- Dönüşlerdeki küçük lokalizasyon hataları duvarların local costmap'te hafifçe kaymış konumda işaretlenmesine yol açabilir; bu durum dar geçişlerde zaman zaman kısa süreli "geçerli yörünge yok" durumlarına neden olur.
- DWB geri hareket etmez; robotu sıkıştığı yerden yalnızca backup recovery kurtarabilir.
- Simülasyon deterministik değildir; aynı hedefler farklı çalıştırmalarda farklı davranabilir.
- Gazebo, RViz ve Nav2 aynı bilgisayarda çalışmaktadır; ekran kaydı sırasında kontrol döngüsü 20 Hz'in altına düşmüştür.
- Robot (0.85 × 0.68 m), yaklaşık 1 m genişliğindeki geçişler için büyüktür; bu nedenle güney odaya hedef konulmamıştır.
- Robotun görüş alanı dışında kaldırılan bir engel, bir LiDAR ışını o hücrelerden geçene kadar global costmap'te kalır. Bu, costmap'in tasarımı gereğidir; costmap ayrıca `clear_entirely_global_costmap` servisiyle temizlenebilir.

## 9. Katkı

| İş | Dosyalar |
|---|---|
| Nav2 araştırması ve paket seçimi | Bu rapor |
| Nav2 parametre konfigürasyonu | `robot_simulation/config/nav2_params.yaml` |
| Nav2 entegrasyonu ve lifecycle manager | `robot_simulation/launch/navigation.launch.py`, `package.xml` |
| Navigasyon için RViz konfigürasyonu | `robot_simulation/rviz/navigation.rviz`, `CMakeLists.txt` |
| Sıralı hedef düğümü | `robot_behavior/robot_behavior/goal_sender.py`, `setup.py`, `package.xml` |
| Odometri teşhisi ve caster sürtünmesi düzeltmesi (Üye 1 ile) | `robot_description/urdf/robot.urdf.xacro` |
| AMCL otomatik başlangıç pozu (Üye 2 ile) | `robot_simulation/config/amcl.yaml` |
| Navigasyon ve engel testleri, TF ağacı, rqt_graph | `test_results/final_project/` |

## 10. Videolar

Videolar `test_results/final_project/navigation/` klasöründedir:

- `goal_sender_4_hedef.mp4` – dört sıralı hedef
- `yeni_engel_testi.mp4` – yeni engelden kaçış
- `recovery_ornegi.mp4` – ilk G2 konumunda recovery (Bölüm 7.6)
