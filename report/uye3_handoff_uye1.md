# Üye 3'ten Üye 1'e: README ve Genel Rapor İçin Navigasyon Notu

Bu not, genel proje README'si ile genel proje raporuna eklenmesi gereken planlama ve navigasyon bilgilerini özetler. Ayrıntılar `report/uye3_planning_navigation.md` dosyasındadır. Bütün çalışmalar `feature/navigation` dalındadır.

## 1. Durum özeti

- Nav2 entegre edildi ve test edildi. Global planner NavFn, local planner (controller) DWB'dir.
- Tek komutla başlatma çalışıyor: Gazebo, robot, kayıtlı harita, AMCL, Nav2 ve RViz birlikte açılıyor.
- Sıralı dört hedef testi başarılı oldu (G1–G4). Ödev en az üç hedef istiyor.
- Haritadan sonra eklenen yeni engelin etrafından otonom geçiş testi başarılı (`SUCCEEDED`). Üye 1 handoff notundaki "Nav2 ile otonom kaçınma testi henüz yapılmadı" cümlesi artık geçerli değil; güncellenebilir.
- RViz'de global plan (sarı), local plan (yeşil), global costmap ve local costmap birlikte görünüyor.
- Tam TF ağacı doğrulandı: `map → odom → base_footprint → base_link → sensörler`. Tüm Nav2 düğümleri `use_sim_time: true` ile çalışıyor.

## 2. README'ye eklenecekler

### 2.1 Gereksinimler

Mevcut listeye şunlar eklenmeli:

- `nav2_bringup` (NavFn, DWB, AMCL, Map Server ve `nav2_rviz_plugins` dahil Nav2 paketleri)
- `nav2_simple_commander` (`goal_sender` düğümü için)
- `slam_toolbox` (Üye 2)
- İsteğe bağlı: `ros-lyrical-rqt-tf-tree` ve `rqt_graph` (TF ağacı ve düğüm grafiği için)

`rosdep install --from-paths . --ignore-src -r -y` komutu bu bağımlılıkları `package.xml` dosyalarından kurar.

### 2.2 Proje yapısına eklenen dosyalar

```text
robot_simulation/
├── launch/
│   ├── final_simulation.launch.py   # Üye 1: final dünya
│   ├── mapping.launch.py            # Üye 2: SLAM
│   └── navigation.launch.py         # Üye 3: harita + AMCL + Nav2 + RViz
├── config/
│   ├── local_costmap.yaml           # Üye 1
│   ├── slam_toolbox.yaml            # Üye 2
│   ├── amcl.yaml                    # Üye 2
│   └── nav2_params.yaml             # Üye 3: planner, controller, costmap'ler
├── maps/final_map.pgm, final_map.yaml   # Üye 2
├── rviz/navigation.rviz             # Üye 3
└── worlds/final_world.sdf, final_test_obstacle.sdf   # Üye 1
robot_behavior/robot_behavior/goal_sender.py         # Üye 3: sıralı hedefler
report/                              # üye raporları
test_results/final_project/          # final kanıtları (navigation/ alt klasörü Üye 3)
```

### 2.3 Navigasyonu çalıştırma

Her yeni terminalde önce şunlar çalıştırılmalı (depo kökünde):

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
```

Terminal 1, sistemin tamamı:

```bash
ros2 launch robot_simulation navigation.launch.py
```

Nav2 düğümleri 8 s gecikmeyle başlar. "Managed nodes are active" mesajı iki kez görülünce sistem hazırdır. Başlangıç pozu AMCL'de otomatik verilir (harita orijini, Gazebo'da `x=-4.8, y=0`); RViz'de "2D Pose Estimate" gerekmez.

Terminal 2, sıralı dört hedef:

```bash
ros2 run robot_behavior goal_sender --ros-args -p use_sim_time:=true
```

Tek bir hedef RViz'deki "Nav2 Goal" aracıyla da verilebilir.

Yeni engel testi (Terminal 2):

```bash
ros2 run ros_gz_sim create -world final_world -file $(ros2 pkg prefix robot_simulation)/share/robot_simulation/worlds/final_test_obstacle.sdf -name new_obstacle -x -1.8 -y 0.0 -z 0.0
```

```bash
ros2 action send_goal /navigate_to_pose nav2_msgs/action/NavigateToPose "{pose: {header: {frame_id: map}, pose: {position: {x: 9.0, y: 0.0}, orientation: {w: 1.0}}}}"
```

### 2.4 Sorun giderme (README'ye kısa bir bölüm olarak eklenebilir)

- `Package ... not found`: terminalde `install/setup.bash` source edilmemiştir.
- Hedef reddediliyor (`Goal was rejected`) veya `bt_navigator` etkinleşmiyor: Arkada eski süreçler kalmış olabilir. Tüm ROS/Gazebo süreçleri kapatılıp Fast DDS bellek dosyaları silinmeli, sonra yeniden başlatılmalı:

```bash
ros2 daemon stop
```

```bash
rm -f /dev/shm/fastrtps_* /dev/shm/sem.fastrtps_* /dev/shm/fast_datasharing_*
```

- Kaldırılan engelin izi global costmap'te kalırsa:

```bash
ros2 service call /global_costmap/clear_entirely_global_costmap nav2_msgs/srv/ClearEntireCostmap
```

## 3. Genel rapora eklenecekler

### 3.1 Sistem mimarisi

- Veri akışı şöyledir: `/scan` → AMCL + global/local costmap + collision monitor; `/map` → AMCL + global costmap. `planner_server` (NavFn), `/plan`'ı yayınlar. `controller_server` (DWB), `/local_plan` ve `/cmd_vel_nav`'ı yayınlar. Komut `velocity_smoother` ve `collision_monitor`'den geçer ve Gazebo'ya `/cmd_vel` (`Twist`) olarak ulaşır.
- İki lifecycle manager vardır: lokalizasyon (map_server, amcl) ve navigasyon (11 Nav2 düğümü).
- Global costmap `map` çerçevesindedir: static, obstacle ve inflation katmanlarından oluşur. Local costmap `odom` çerçevesinde, 5 × 5 m'lik rolling window'dur. İkisi de aynı footprint'i ve 0.60 m inflation kullanır.
- Kullanılabilecek şekiller: `test_results/final_project/tf_tree.png`, `rqt_graph_navigation.png`.

### 3.2 Sonuç tablosu (Üye 3 kısmı)

| Test | Sonuç |
|---|---|
| G1 (0.3, 3.0), G2 (7.2, 1.6), G3 (9.0, 0.0), G4 (0.0, 0.0) | 4/4 başarılı, her biri ~12–30 s; tek recovery G2'de local costmap temizleme |
| Yeni engel, map (3.0, 0.0) | Başarılı; robot önce kuzeyden denedi, plan güneye geçti, engel güneyden dolaşıldı |
| Topic frekansları | `/plan` 0.98 Hz, `/local_plan` 20 Hz, global costmap ~1 Hz, local costmap ~2 Hz |
| Lokalizasyon doğruluğu (dönüş sonrası) | AMCL ~3 cm, odometri ~15 cm hata |

### 3.3 Ekipler arası etkisi olan değişiklikler

Bu değişiklikler başka üyelerin dosyalarına dokunur; genel raporda "entegrasyon" başlığında anılmalıdır.

| Değişiklik | Dosya | İlgili üye | Neden |
|---|---|---|---|
| Caster sürtünmesi `mu1 = mu2 = 0` | `robot_description/urdf/robot.urdf.xacro` | Üye 1 | Dönüşlerde tekerlek kayıyor, odometri ~100° ve 0.7 m sapıyordu |
| AMCL otomatik başlangıç pozu (0, 0, 0) | `robot_simulation/config/amcl.yaml` | Üye 2 | Nav2 elle poz verilmeden etkinleşsin |
| Local costmap bloğu Nav2'ye aynen aktarıldı | `nav2_params.yaml` | Üye 1 | Arayüz sözleşmesine uyum |
| `enable_stamped_cmd_vel: false` | `nav2_params.yaml` | Üye 1 | Gazebo köprüsü `Twist` bekliyor |

### 3.4 Karşılaşılan önemli problemler (genel rapor için kısa hali)

1. Lyrical'ın `navigation_launch.py` dosyası lifecycle manager başlatmıyor; ayrı bir lifecycle manager eklendi.
2. `TwistStamped`/`Twist` uyumsuzluğu nedeniyle robot hareket etmiyordu.
3. Caster sürtünmesi odometriyi bozuyordu (bkz. 3.3).
4. Global costmap'te `max_obstacle_height` 0.0 kaldığı için yeni engeller işaretlenmiyor, global plan engelin içinden geçiyordu; 1.5 m yapılarak düzeltildi.
5. Bir hedef engele çok yakındı (0.73 m; robot köşe yarıçapı 0.59 m) ve robot sıkışıyordu; hedef taşındı.

### 3.5 Sınırlamalar

- DWB geri gidemez; sıkışmadan yalnızca backup recovery kurtarır.
- Robot büyük olduğundan (0.85 × 0.68 m) güney odaya hedef konulmadı.
- Simülasyon deterministik değildir; aynı hedeflerde nadiren recovery görülebilir.
- Gazebo, RViz ve Nav2 aynı bilgisayarda çalıştığı için ekran kaydı sırasında kontrol döngüsü yavaşlayabilir.

## 4. Kanıt dosyaları

- Rapor: `report/uye3_planning_navigation.md`
- Görüntüler ve videolar: `test_results/final_project/navigation/`
  - `goal_sender_4_hedef.mp4`, `yeni_engel_testi.mp4`, `recovery_ornegi.mp4`
  - `11_dort_gorsellestirme_birlikte.png` (dört görselleştirme tek resimde; README için uygun)
- TF ve grafik: `test_results/final_project/tf_tree.png`, `rqt_graph.png`, `rqt_graph_navigation.png`

## 5. Depoda temizlenebilecekler (öneri)

Kökteki `xlas`, `frames_*.gv` ve `frames_*.pdf` dosyaları ile `.DS_Store` dosyaları projeye ait görünmüyor. Bunlar ekipçe onaylanırsa silinebilir, `.DS_Store` da `.gitignore`'a eklenebilir.
