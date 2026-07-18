Forge Neo / Dynamic Prompts ローカル改造版
Balanced Wildcard Selection
============================================

対象
----
ユーザー提供の sd-dynamic-prompts v2.17.1 をベースに改造しています。
dynamicprompts 0.31.x 用です。

追加した動作
------------
Dynamic Prompts の画面に「Balanced wildcard selection」を追加しています。
初期状態では有効です。

有効時は、ワイルドカードファイルごとに独立した抽選履歴を保持します。
各ファイル内では、すべての行が1回ずつ選ばれるまで同じ行を再選択しません。
全行を使用すると、そのファイルだけをリセットし、新しいランダム順で次の周回に入ります。

ネストしたファイルも同じルールで個別管理します。

例：
__SDXL/ill_situations__
  -> ill_situations_1
  -> ill_situations_3
  -> ill_situations_4
  -> ill_situations_2
  -> ill_situations_9
  ...

上位ファイルから毎回1項目だけ選び、その参照先からも1項目だけ選びます。
ill_situations_1 の中身を全部消化してから ill_situations_2 に進む動作ではありません。

履歴について
------------
・履歴はForge Neoを終了するまで保持されます。
・Foreverで次の生成処理に移っても保持されます。
・各ワイルドカードファイルの履歴は独立しています。
・ポジティブプロンプトとネガティブプロンプトの履歴も分離しています。
・ファイル内容を変更した場合、そのファイルの履歴は自動的に作り直されます。
・「Reset balanced wildcard history」で全履歴を手動リセットできます。
・周回の最後と次の周回の最初が同じ文章になることは、他の候補がある限り避けます。

重みについて
------------
ライブラリが重み付き項目として認識する項目は、周回内の選ばれやすい順番に影響します。
ただし偏り防止を優先するため、低い重みの項目も1周につき最終的に1回は選ばれます。

注意
----
・Combinatorial generation が有効な場合、この機能は使用しません。
・Jinja2 templates は従来のJinja処理を使用するため、この機能の対象外です。
・履歴があるため、同じSeedだけでは過去と完全に同じプロンプトにならない場合があります。
  完全に最初から再現したい場合は、先に履歴をリセットしてください。
・拡張機能をGit更新すると、ローカル改造が上書きされる可能性があります。

導入
----
1. Forge Neoを完全に終了します。
2. 現在の extensions/sd-dynamic-prompts フォルダをバックアップします。
3. このZIP内の sd-dynamic-prompts フォルダで既存フォルダを置き換えます。
4. Forge Neoを起動します。
5. Dynamic Prompts内に「Balanced wildcard selection」が表示されていることを確認します。

主な変更ファイル
----------------
・sd_dynamic_prompts/balanced_wildcards.py（新規）
・sd_dynamic_prompts/generator_builder.py
・sd_dynamic_prompts/dynamic_prompting.py
・tests/prompts/test_balanced_wildcards.py（テスト）
