# Üye 1'den Üye 2 ve Üye 3'e entegrasyon notu

Bu not, mevcut `mobile_robot_project` checkout'undaki Üye 1 arayüzlerini ve test durumunu özetler. Üye 2/3 kendi dallarındaki dosyaları bu projeye entegre ederken bu değerleri temel almalı; farklı bir değer gerekiyorsa önce birlikte kararlaştırılmalıdır.

## Üye 1 tarafından hazırlandı ve doğrulandı

- Midterm diferansiyel sürüşlü robot modeli final Gazebo dünyasında açılıyor ve teleop ile hareket ediyor.
- Final dünya kuzeyde iki oda, koridorun karşı tarafında bir güney odası ve 1.8 m açıklıklar içeriyor. Turuncu engel ana geçişte, turkuaz engel robotun sağ-ön açık alanında kalıyor. `south_crate` alt koridorda `(-0.5, -1.9)`, `east_crate` genişletilmiş kuzeydoğu odasında `(4.5, 2.8)` konumuna taşındı. Kuzey/yan duvarlar ve oda ayırıcı, east crate çevresinde en az 1 m geçiş açıklığı verecek biçimde uzatıldı. 9 Aralık 2026 tarihli Gazebo görüntüleri bu son yerleşimden öncedir; yeni açıklıkları doğrulamaz. 10 Aralık 2026 tarihli teleop testi son yerleşimden önce yapıldığından, yeni düzenin hareket testini kanıtlamaz. Bu sonuçlar otonom Nav2 engel aşımını da doğrulamaz.
- Robotun varsayılan başlangıcı koridorun gerisinde `x=-4.8, y=0.0`; `robot_x` ve `robot_y` launch argümanlarıyla değiştirilebilir. Güncel spawn noktası Gazebo'da görsel olarak doğrulanmıştır.
- `robot_simulation/launch/final_simulation.launch.py` final dünyayı ve robot simülasyonunu başlatır. Mapping/navigation launch'ı kendi RViz'ini çalıştıracaksa `rviz:=false` ile simülasyonun RViz'i kapatılabilir; bu argüman yeniden build sonrası çalıştırıldı ve Gazebo açılırken RViz'in açılmadığı doğrulandı.
- `/scan` — `sensor_msgs/msg/LaserScan`, scan frame `lidar_link`.
- `/odom` — `nav_msgs/msg/Odometry`, header `odom`, child `base_footprint`.
- `/cmd_vel` — `geometry_msgs/msg/Twist`; Gazebo DiffDrive bu topic'i dinliyor.
- `/imu/data` — `sensor_msgs/msg/Imu`, frame `imu_link`.
- `/clock` — Gazebo simülasyon saati.
- Gazebo `odom → base_footprint`, robot state publisher `base_footprint → base_link` ve sensör frame dönüşümlerini sağlar. `map → odom`, mapping sırasında SLAM; localization/navigation sırasında AMCL tarafından yayımlanmalıdır.
- DiffDrive hız sınırları: doğrusal 0,50 m/s, açısal 1,00 rad/s.
- Robot footprint'i yaklaşık 0,85 m × 0,68 m ve footprint padding 0,02 m.
- Local Costmap YAML: `robot_simulation/config/local_costmap.yaml`. Bağımsız lifecycle düğümüyle çalıştırıldı. Frame `odom`, base frame `base_link`, rolling window 5 m × 5 m, çözünürlük 0,05 m, update 5 Hz, publish 2 Hz. `/scan` LaserScan obstacle source olarak `marking` ve `clearing` kullanır. Inflation radius 0,60 m, cost scaling factor 4,0.
- Geçici `final_test_obstacle`, Gazebo'da oluşturulup RViz costmap'te gözlendi; kaldırılınca Gazebo Entity Tree'den ve ilgili costmap izinden kayboldu. Silme servisi `data: true` döndürdü.
- Bu standalone test Nav2'nin hedefe giderken otonom engelden kaçmasını henüz doğrulamaz.

## Ekip entegrasyonunda aynı tutulması gerekenler

1. Global Costmap `global_frame: map`, Local Costmap `global_frame: odom` kullanmalı.
2. İki costmap de `robot_base_frame: base_link` ve aynı footprint/padding değerlerini kullanmalı.
3. LiDAR kaynağı `/scan` (`sensor_msgs/msg/LaserScan`, `lidar_link`); odometri `/odom` (`nav_msgs/msg/Odometry`, `odom → base_footprint`).
4. Nav2 controller ve varsa velocity smoother, DiffDrive sınırlarını aşmamalı: `max_vel_x ≤ 0.50`, `max_vel_theta ≤ 1.00`.
5. Nav2 command zinciri `/cmd_vel` üzerinde `geometry_msgs/msg/Twist` ile uyumlu olmalı. ROS 2/Nav2 yapılandırmasında stamped velocity seçeneği sunan publisher/subscriber'larda `enable_stamped_cmd_vel: false` ayarlanmalı.
6. Mapping, localization, Nav2 ve RViz dahil simülasyon zamanını kullanan düğümlerde `use_sim_time: true` olmalı.
7. `map → odom → base_footprint → base_link → lidar_link/imu_link` tam TF ağacı oluşmalı; `rqt_tf_tree` ile doğrulanıp rapor için ekran görüntüsü alınmalı.

## Üye 2'den entegrasyon için beklenenler

- `mapping.launch.py` ve SLAM parametre dosyası.
- Oluşturulmuş ve kalite kontrolü yapılmış harita: `.pgm` ve `.yaml`.
- Kaydedilmiş haritayla localization parametreleri/launch yapılandırması (örn. AMCL).
- Normal başlangıç ve yanlış başlangıç pozu test sonuçları; yakınsama/sınırlama açıklaması.
- SLAM veya AMCL çalışırken tam TF ağacı kanıtı için `map → odom` yayını.

## Üye 3'ten entegrasyon için beklenenler

- Planner/controller seçimi ve gerekçesi; Nav2 parametre dosyası.
- Global Costmap parametreleri; Üye 1 footprint/frame/topic ile uyum.
- `navigation.launch.py`: Gazebo + robot + saved map + localization + Nav2 + RViz.
- Üye 1'in `local_costmap` bloğunun Controller Server içindeki Local Costmap'e aktarımı.
- `/cmd_vel` tipi ve velocity chain uyumu doğrulaması.
- En az üç ardışık hedef testi; global/local plan ve global/local costmap RViz görüntüleri.
- Harita kaydedildikten sonra eklenen yeni engelin etrafından Nav2 robotunun otonom dolaştığı ortak test.

## Mevcut kanıt dosyaları

`test_results/final_project/` içindeki Gazebo, RViz ve Local Costmap ekran görüntüleri son crate/duvar açıklık revizyonundan önce alınmıştır. Görüntüler önceki dünya düzeninde sensör algılaması ve costmap güncellemesini doğrular; yeni geometriyi veya yeni düzende robotun teleop hareketini/Nav2 ile otonom engel aşmasını doğrulamaz.

## Ekip arkadaşlarına gönderilecek kısa mesaj

> Üye 1 tarafında final dünya, robot hareketi, `/scan`, `/odom`, `/imu/data`, `/clock` ve bağımsız Local Costmap hazır ve test edildi. Arayüz sözleşmesi: `/scan` LaserScan (`lidar_link`), `/odom` Odometry (`odom → base_footprint`), `/cmd_vel` Twist, base frame `base_link`; DiffDrive limitleri 0,50 m/s ve 1,00 rad/s. Footprint yaklaşık 0,85 × 0,68 m, padding 0,02 m. Local Costmap: global frame `odom`, rolling 5 × 5 m, 0,05 m çözünürlük, `/scan` marking+clearing; YAML `robot_simulation/config/local_costmap.yaml`. İki costmap'te aynı footprint kullanılsın; global frame `map` olsun. Tüm simülasyon düğümlerinde `use_sim_time: true`, Nav2 velocity chain `/cmd_vel` için Twist ile uyumlu ve stamped velocity kapalı olsun. Lütfen `mapping.launch.py`, SLAM/localization YAML'ları, `.pgm`+`.yaml` harita, `navigation.launch.py`, Nav2 YAML ve hedef/yanlış-pose test kanıtlarını hangi dalda olduğuyla iletin. Birleştikten sonra tam TF ağacını, üç hedefi ve harita sonrası yeni engelden Nav2 kaçınmasını birlikte doğrulayacağız. Mevcut bağımsız engel testi algılamayı/temizlemeyi kanıtlıyor; Nav2 ile otonom kaçınma testi henüz yapılmadı.
