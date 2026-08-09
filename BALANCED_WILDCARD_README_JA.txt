Forge Neo / Dynamic Prompts ローカル改造版
Balanced Wildcard Selection v2
============================================

対象
----
ユーザー提供の sd-dynamic-prompts v2.17.1 をベースに改造しています。
dynamicprompts 0.31.x 用です。

追加した動作
------------
Dynamic Prompts の画面に「Balanced wildcard selection」を追加しています。
この機能は初期状態ではOFFです。
「Balance wildcard files」にチェックを入れた生成だけで有効になります。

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

History reset interval
----------------------
「History reset interval」で自動リセットのタイミングを設定できます。

-1：従来のBalanced動作です。
    各ファイルは、そのファイルの全候補を使い切った時だけ個別にリセットします。

1以上：指定枚数のプロンプトを生成した後、その履歴グループを自動リセットします。
例：50の場合、1～50枚目まで履歴を使用し、51枚目の生成前にリセットします。

ポジティブプロンプトとネガティブプロンプトは、従来どおり別履歴・別カウンターです。
0など-1以外の1未満の値は、自動リセットなし（-1相当）として扱います。

履歴について
------------
・履歴はForge Neoを終了するまで保持されます。
・Foreverで次の生成処理に移っても保持されます。
・各ワイルドカードファイルの履歴は独立しています。
・ポジティブプロンプトとネガティブプロンプトの履歴も分離しています。
・ファイル内容を変更した場合、そのファイルの履歴は自動的に作り直されます。
・「Reset balanced wildcard history」で全履歴と枚数カウンターを手動リセットできます。
・周回の最後と次の周回の最初が同じ文章になることは、他の候補がある限り避けます。
・チェックをOFFにしている間は通常のDynamic Prompts抽選を使い、Balanced履歴は消費しません。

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

導入（旧改造版からの更新）
--------------------------
1. Forge Neoを完全に終了します。
2. 念のため現在の extensions/sd-dynamic-prompts をバックアップします。
3. パッチZIP内の sd-dynamic-prompts フォルダを既存フォルダへ上書きします。
4. Forge Neoを起動します。
5. Dynamic Prompts内でチェックが初期OFFになっていることと、
   「History reset interval」が表示されていることを確認します。

主な変更ファイル
----------------
・sd_dynamic_prompts/balanced_wildcards.py
・sd_dynamic_prompts/generator_builder.py
・sd_dynamic_prompts/dynamic_prompting.py
・tests/prompts/test_balanced_wildcards.py
