import json, pathlib
base = pathlib.Path('/home/hatch/workspace/hsk3-listening/dialogues')
data = json.loads((base / 'scripts.json').read_text(encoding='utf-8'))
by_id = {d['id']: d for d in data['dialogues']}

def add(did, turns, at=None):
    d = by_id[did]
    if at is None:
        d['turns'].extend(turns)
    else:
        d['turns'][at:at] = turns

# 1. mua-sam: insert before the last two turns (going to restaurant)
add('mua-sam', [
    {"s": "1", "vi": "Đôi dép này bao nhiêu tiền?", "zh": "这双凉鞋多少钱？"},
    {"s": "2", "vi": "Sáu mươi đồng, không đắt. Mùa hè đi rất mát.", "zh": "六十块，不贵。夏天穿很凉快。"},
    {"s": "1", "vi": "Được, chúng ta mua nhé. Nhân viên ơi, chúng tôi lấy cái áo phông này và đôi dép này.", "zh": "好，我们买吧。服务员，我们要这件T恤和这双凉鞋。"},
    {"s": "2", "vi": "Tổng cộng bao nhiêu tiền?", "zh": "一共多少钱？"},
    {"s": "1", "vi": "Tổng cộng một trăm sáu mươi đồng.", "zh": "一共一百六十块。"},
    {"s": "2", "vi": "Hôm nay mình rất vui, mua được quần áo mình thích.", "zh": "今天我很高兴，买到了喜欢的衣服。"},
    {"s": "1", "vi": "Mình cũng rất vui. Sau này chúng ta còn cùng đến mua đồ.", "zh": "我也很高兴。以后我们还一起来买东西。"},
], at=10)

# 2. ga-tau: insert after buying water (index 8)
add('ga-tau', [
    {"s": "2", "vi": "Trong ga có một cửa hàng lớn, chúng ta đi xem nhé.", "zh": "火车站里有一个大商店，我们去看看。"},
    {"s": "1", "vi": "Được. Trong cửa hàng rất đông người, nhân viên rất bận.", "zh": "好。商店里人很多，服务员很忙。"},
    {"s": "2", "vi": "Chúng ta mua hai chai nước và một ít trái cây nhé. Trên tàu ăn trái cây rất tốt.", "zh": "我们买两瓶水和一点儿水果吧。火车上吃水果很好。"},
    {"s": "1", "vi": "Được. Trái cây bao nhiêu tiền một cân?", "zh": "好。水果多少钱一斤？"},
    {"s": "2", "vi": "Hai mươi đồng một cân. Chúng ta mua hai cân nhé.", "zh": "二十块一斤。我们买两斤吧。"},
    {"s": "1", "vi": "Được. Mua xong, chúng ta đi sân ga số 3 đợi tàu nhé.", "zh": "好。买完了，我们去三号站台等火车吧。"},
], at=8)

# 3. nha-hang: insert before "菜来了" (index 9)
add('nha-hang', [
    {"s": "1", "vi": "Nhân viên ơi, món này trong thực đơn có nghĩa là gì? Mình không hiểu.", "zh": "服务员，菜单上这个菜是什么意思？我不懂。"},
    {"s": "2", "vi": "Món này là cá, rất ngon. Cậu muốn ăn không?", "zh": "这个菜是鱼，很好吃。你想吃吗？"},
    {"s": "1", "vi": "Được, chúng ta gọi món này nhé. Gọi thêm một món rau nữa.", "zh": "好，我们点这个菜吧。再点一个蔬菜。"},
    {"s": "2", "vi": "Được. Sữa tốt cho sức khỏe, mình ngày nào cũng phải uống sữa.", "zh": "好。牛奶对身体好，我每天都要喝牛奶。"},
    {"s": "1", "vi": "Đúng. Ăn cơm xong, chúng ta đi cửa hàng mua trái cây, trái cây rất tươi, vị rất ngon.", "zh": "对。吃完饭，我们去商店买水果，水果很新鲜，味道很好。"},
], at=9)

# 4. san-bay: insert before "登机口在哪边" (index 6)
add('san-bay', [
    {"s": "1", "vi": "Vali của mình rất nặng, cậu giúp mình cầm một chút, được không?", "zh": "我的箱子很重，你帮我拿一下，好吗？"},
    {"s": "2", "vi": "Được, không vấn đề. Mình giúp cậu cầm vali.", "zh": "好，没问题。我帮你拿箱子。"},
    {"s": "1", "vi": "Cảm ơn cậu. Trong sân bay có một cửa hàng lớn, chúng ta đi mua một ít đồ nhé.", "zh": "谢谢你。机场里有一个大商店，我们去买一点儿东西吧。"},
    {"s": "2", "vi": "Được. Chúng ta mua hai chai nước, trên máy bay uống nước rất thoải mái.", "zh": "好。我们买两瓶水，飞机上喝水很舒服。"},
    {"s": "1", "vi": "Đúng. Trên máy bay không thể gửi tin nhắn, nhưng có thể đọc sách.", "zh": "对。飞机上不能发短信，可是可以看书。"},
    {"s": "2", "vi": "Đúng. Đến Thượng Hải, chúng ta đi khách sạn nghỉ ngơi trước, rồi đi xem chỗ mới.", "zh": "对。我们到了上海，先去宾馆休息，然后去看新地方。"},
], at=6)

# 5. benh-vien: append before the last two turns
add('benh-vien', [
    {"s": "1", "vi": "Hôm nay mình không thể đi học, phải ở nhà nghỉ ngơi cho tốt.", "zh": "我今天不能去上课了，要在家好好休息。"},
    {"s": "2", "vi": "Đúng. Cậu ở nhà nghỉ ngơi, khỏe rồi hãy đi học.", "zh": "对。你在家休息，身体好了再去上课。"},
    {"s": "1", "vi": "Được. Ngày mai cậu đến thăm mình không?", "zh": "好。你明天来看我吗？"},
    {"s": "2", "vi": "Được, ngày mai mình đến thăm cậu, còn mua trái cây cho cậu. Trái cây tốt cho sức khỏe.", "zh": "好，我明天来看你，还给你买水果。水果对身体好。"},
], at=10)

# 6. hoi-duong: append
add('hoi-duong', [
    {"s": "1", "vi": "Trước trường học có một cửa hàng không? Mình muốn mua nước.", "zh": "学校前面有一家商店吗？我想买水。"},
    {"s": "2", "vi": "Có, trước trường học có một cửa hàng lớn, đồ rất rẻ.", "zh": "有，学校前面有一家大商店，东西很便宜。"},
    {"s": "1", "vi": "Được. Chúng ta đi cửa hàng mua nước trước, rồi đi trường.", "zh": "好。我们先去商店买水，然后去学校。"},
    {"s": "2", "vi": "Được. Mua nước xong, chúng ta đi bộ đến trường, trên đường có thể vừa đi vừa trò chuyện.", "zh": "好。买完水，我们走路去学校，路上可以一边走路一边聊天。"},
    {"s": "1", "vi": "Được. Đến trường, mình đi phòng học trước, thầy giáo đang giới thiệu một bạn cùng lớp mới.", "zh": "好。到了学校，我先去教室，老师正在介绍一位新同学。"},
    {"s": "2", "vi": "Được. Bạn cùng lớp mới thích kéo nhị hồ, cũng thích chơi piano.", "zh": "好。新同学喜欢拉二胡，也喜欢弹钢琴。"},
])

# 7. khach-san: insert before "晚安" (index 11)
add('khach-san', [
    {"s": "1", "vi": "Trong phòng có ti vi không? Buổi tối mình muốn xem ti vi.", "zh": "房间里有电视吗？晚上我想看电视。"},
    {"s": "2", "vi": "Có, trong phòng có ti vi, còn có một cái bàn lớn.", "zh": "有，房间里有电视，还有一个大桌子。"},
    {"s": "1", "vi": "Được. Trên bàn có trái cây không? Mình muốn ăn trái cây.", "zh": "好。桌子上有水果吗？我想吃水果。"},
    {"s": "2", "vi": "Có, trên bàn có trái cây tươi, vị rất ngon.", "zh": "有，桌子上有新鲜的水果，味道很好。"},
    {"s": "1", "vi": "Được. Sáng mai tám giờ dậy, chúng ta đi nhà hàng ăn cơm trước, rồi đi xem chỗ mới.", "zh": "好。明天早上八点起床，我们先去饭店吃饭，然后去看新地方。"},
    {"s": "2", "vi": "Được. Ăn cơm xong, chúng ta ngồi xe buýt đi, rất tiện.", "zh": "好。吃完饭，我们坐公交车去，很方便。"},
], at=11)

(base / 'scripts.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')

import re
from pypinyin import lazy_pinyin, Style
for d in data['dialogues']:
    chars = sum(len(re.sub(r'[^\u4e00-\u9fffA-Za-z]', '', t['zh'])) for t in d['turns'])
    for t in d['turns']:
        t['py'] = ' '.join(lazy_pinyin(t['zh'], style=Style.TONE))
    txt = '\n'.join(f"Speaker {t['s']}: {t['zh']}" for t in d['turns'])
    (base / 'txt' / f"{d['slug']}.txt").write_text(txt + '\n', encoding='utf-8')
    print(d['slug'], 'turns:', len(d['turns']), 'chars:', chars)
(base / 'scripts.json').write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
print('done')
