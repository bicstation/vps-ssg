var botName = "Admin",
botAvatar = "",
conversationData = {"homepage": {1: { "statement": [ 
"私の名前は Admin で、このサイトの所有者です。ここであなたのアシスタントになりたいと思っています。", 
"いくつか質問があります。", 
"あなたのお名前は ?", 
], "input": {"name": "name", "consequence": 1.2}},1.2:{"statement": function(context) {return [ 
"はじめまして、" + ( ( typeof context === 'object' && context !== null && context.hasOwnProperty('name') ) ? context.name : '' )  + "!", 
"ご覧のとおり、まもなくサイトが開設されます。", 
"早く見てみたい気持ちでいっぱいかと思いますが、完了までに数日かかります。", 
"最初に見たいですか ?", 
];},"options": [{ "choice": "さらに詳しく教えてください","consequence": 1.4},{ 
"choice": "退屈","consequence": 1.5}]},1.4: { "statement": function(context) {return [ 
"いいね! ここにメールを残してください。準備ができたらメッセージをお送りします。", 
];}, "email": {"email": "email", "consequence": 1.6}},1.5: {"statement": function(context) {return [ 
"それは残念です。" + ( ( typeof context === 'object' && context !== null && context.hasOwnProperty('name') ) ? context.name : '' )  + " さん、またお会いできますように。", 
];}},1.6: { "statement": function(context) {return [ 
"やった ! ありがとう、またここでお会いしましょう !", 
"すてきな一日を !", 
];}}}};