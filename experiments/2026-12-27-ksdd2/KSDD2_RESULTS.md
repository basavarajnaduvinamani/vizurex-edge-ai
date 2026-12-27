# KolektorSDD2 results

Real production images (KolektorSDD2), non-commercial licence; not our partner's parts.

Fixed protocol and split are in PROTOCOL.md and split.json. Train: 2,331 images (2,085 normal, 246 defective excluded). Test: 1,004 (894 normal, 110 defective). Calibration: 417; reference pool: 1,668. Two exact archive copies excluded by canonical numeric filenames.

|k|seed|AUROC [95% bootstrap CI]|caught/110|false alarms/894|component median ms (n=20)|
|---|---|---|---|---|---|
|16|0|0.9589282082570674 [0.9310644193613992, 0.9794338519422413]|73/110|17/894|70.38135000038892|
|16|1|0.959253609924751 [0.9278691275167785, 0.9815759101077894]|75/110|6/894|70.94755000434816|
|16|2|0.9529794590197275 [0.9211607687614398, 0.9756169920683344]|77/110|18/894|70.56474998535123|
|8|0|0.961653447223917 [0.9376705816554809, 0.9780496237543217]|71/110|17/894|63.58084999374114|
|8|1|0.9521252796420582 [0.9181464815944682, 0.9769091925971121]|73/110|19/894|63.72775000636466|
|full|0|0.9667988610941631 [0.9391811572096808, 0.986150345739272]|88/110|18/894|206.10820000001695|
|full|1|0.9677140532845231 [0.9411894956274153, 0.9863862619483424]|88/110|16/894|205.7978499942692|
|full|2|0.9680089485458613 [0.940742830994509, 0.9862436444986781]|87/110|16/894|205.89744999597315|

Incomplete conditions have no reported result. GPU timing is the sum of separately measured encoder and warm-search components; decode/resize excluded. Bounds and exact commands/commits are in per-condition JSON. No partner deployment is implied.
