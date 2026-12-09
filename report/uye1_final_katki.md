# Üye 1 — Teknik Katkı ve Test Sonuçları

Bu belge, mobil robot final projesinde Üye 1 tarafından hazırlanan robot/simülasyon arayüzlerini ve yürütülen doğrulamaları kaydeder. Nav2 ile bütünleşik haritalama, localization ve otonom engelden kaçınma sonuçları ekip entegrasyonundan sonra eklenmelidir.

## Robot, simülasyon ve arayüzler

Midterm projesindeki diferansiyel sürüşlü mobil robotun URDF/Xacro modeli final simülasyonunda kullanılmıştır. `final_world.sdf` dünyası iki kuzey odasına ek olarak koridorun karşı tarafında bir güney odası, 1,8 m açıklıklı geçişler ve farklı geometrilerde/renklerde engeller içerir. Turuncu engel ana geçişte, turkuaz engel robotun başlangıcının sağ-ön tarafındaki açık alanda `south_crate` yakınındadır. Robotun varsayılan başlangıç konumu koridorun gerisinde `x=-4.8, y=0.0` olarak ayarlanmış; `robot_x` ve `robot_y` launch argümanları eklenmiştir.

9 Aralık 2026 tarihli Gazebo görüntüleri, güncellenmiş dünyanın ve robotun başlangıç konumunun yüklendiğini doğrular. Robotun önceki dünya düzenindeki koridor/kapı teleop sürüşü de gözlenmiştir. 10 Aralık 2026 tarihli hareket testinde robot güncel world üzerinde teleop ile hareket ettirilmiş; Gazebo'daki hareketle birlikte `/odom` pozisyonunun yaklaşık `x=7.95 m`, `y=-0.42 m` olduğu görülmüştür. Bu sonuç güncel dünyada hareket ve odometri yanıtını doğrular; Nav2 ile otonom engel aşımını doğrulamaz.

ROS arayüzleri `/scan` (`sensor_msgs/msg/LaserScan`, `lidar_link`), `/odom` (`nav_msgs/msg/Odometry`, `odom`), `/imu/data` (`sensor_msgs/msg/Imu`, `imu_link`), `/cmd_vel` (`geometry_msgs/msg/Twist`) ve `/clock` (`rosgraph_msgs/msg/Clock`) olarak yapılandırılmıştır. `/scan`, `/imu/data`, `/odom` ve `/clock` yayınları kontrol edilmiş; robot hareket ederken odometri ve `odom` çerçevesinden sensör çerçevelerine TF dönüşümü gözlenmiştir. Gazebo `odom → base_footprint`, robot state publisher ise `base_footprint → base_link` ve sensör dönüşümlerini sağlar. SLAM/AMCL ile oluşacak tam `map → odom → base_footprint → base_link → sensor frames` ağacı entegrasyonda ayrıca doğrulanmalıdır.

Final simülasyon launch dosyası `rviz:=false` argümanını alt launch'a aktarır. Bu seçenekle Gazebo açılırken RViz'in açılmadığı doğrulanmıştır. Bu, mapping/navigation launch'larının kendi RViz örneklerini yönetebilmesini sağlar.

## LiDAR tabanlı Local Costmap

`robot_simulation/config/local_costmap.yaml` içinde Local Costmap global frame'i `odom`, robot frame'i `base_link` olarak ayarlanmıştır. Rolling window 5 × 5 m, çözünürlük 0,05 m, güncelleme sıklığı 5 Hz ve yayın sıklığı 2 Hz'dir. Yaklaşık 0,85 × 0,68 m robot footprint'ine 0,02 m padding uygulanmıştır.

Obstacle Layer, `/scan` LaserScan verisiyle engel hücrelerini işaretler ve ışınlarla gözlenen boş alanları temizler. `observation_sources` parametresinin tipi ROS 2 düğümünün beklediği biçime getirilmiştir. Inflation Layer yarıçapı 0,60 m, cost scaling factor değeri 4,0'dır. Inflation yarıçapı bir maliyet yayılım parametresidir; fiziksel geçiş mesafesi garantisi değildir.

9 Aralık 2026 testinde bağımsız Local Costmap lifecycle düğümü etkinleştirilmiş; RViz'de `/scan` ve `/local_costmap/costmap` gösterilmiş ve Map durumu `OK` olarak gözlenmiştir. Geçici `final_test_obstacle` modeli Gazebo'ya eklenince LiDAR dönüşleri ve costmap hücreleri değişmiştir. Model kaldırma servisi `data: true` döndürmüş; model Gazebo Entity Tree'den ve ek costmap izinden kaybolmuştur. Bu sonuçlar LiDAR algılama ve costmap temizleme davranışını doğrular. Harita sonrası Nav2'nin hedefe giderken engelin çevresinden otonom geçişini doğrulamaz.

## Kanıt dosyaları

Güncel world ve robot konumu:

- `test_results/final_project/final_world_robot_spawn_2026-12-09.png`

Güncel world üzerindeki RViz ve Local Costmap görüntüleri:

- `test_results/final_project/local_costmap_final_world_ok_2026-12-09.png`
- `test_results/final_project/rviz_capture_2026-12-09_22-42-30.png`
- `test_results/final_project/rviz_capture_2026-12-09_22-43-56.png`
- `test_results/final_project/rviz_capture_2026-12-09_22-44-36.png`

Geçici engelin eklenmesi ve kaldırılması:

- `test_results/final_project/local_costmap_obstacle_added_2026-12-09.png`
- `test_results/final_project/local_costmap_obstacle_removed_2026-12-09.png`

Önceki test oturumlarına ait ek kanıtlar aynı klasörde arşivlenmiştir. `final_world_robot_scan_23-29.png` daha önceki world düzenine aittir; güncel world için yukarıdaki 9 Aralık görüntüsü kullanılmalıdır.

## Ekip entegrasyonunda tamamlanacak doğrulamalar

- Üye 2'nin kaydettiği haritayla SLAM ve localization testleri; normal ve yanlış başlangıç pozu sonuçları.
- Üye 3'ün Nav2 parametreleriyle Local Costmap ve `/cmd_vel` zincirinin bütünleşik doğrulaması.
- `rqt_tf_tree` ile tam TF ağacının görüntülenmesi.
- En az üç ardışık navigation hedefinin tamamlanması ve global/local plan-costmap görüntüleri.
- Harita kaydedildikten sonra eklenen engelden Nav2'nin otonom kaçınmasının canlı test ve kayıtla kanıtlanması.
- Mapping, localization ve navigation senaryolarını içeren yedek demo videosu.
