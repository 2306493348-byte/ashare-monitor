# A股消息后台定时器

本仓库只放固定公开服务的定时检查程序，不存放微博Cookie、手机设备Key或绑定码。

## 给使用者

无需GitHub账号，也无需安装Python或采集程序。

- 看板：https://ashare-daily-review-sylvia-20261206.office809785.chatgpt.site
- 微博具体讨论与新闻：https://ashare-pulse-alerts-20261206.office809785.chatgpt.site/pulse
- iPhone通知绑定：https://ashare-pulse-alerts-20261206.office809785.chatgpt.site/setup

手机用Safari打开看板，点分享→添加到主屏幕→添加。电脑将同一个网址加入收藏夹。网页读取同一份云端数据，不依赖维护者电脑开机。

如需手机新闻提醒：在男朋友自己的iPhone安装Bark并允许通知，复制Bark默认推送地址，在上方绑定页填写维护者私下提供的一次性绑定码和Bark地址，再点击绑定并发送测试通知。必须确认手机实际收到测试。不要把Bark地址、微博会话或绑定码提交到本仓库。

## 后台运行

- 新闻目标每5分钟检查一次，按固定来源和服务端规则去重筛选。
- 社媒仅在北京时间交易窗口且腾讯指数确认当日开市时检查；具体讨论缓存5分钟、大众热榜缓存30分钟。
- GitHub Actions定时运行会有延迟或遗漏，不能承诺每5分钟准点，也不能保证覆盖所有市场突发事件。
- 收盘行情使用主看板独立的16:10采集、17:10补采任务，与本仓库不同。
- 2026-12-06已部署工作流，第一次手动云端运行成功；自然定时运行与手机实际送达需分别验收。

## 维护者

在Actions中打开“A-share news and social checks”查看运行结果，必要时Run workflow手动检查。日志中deviceBound为false说明尚未绑定手机。已配置微博失效、新闻来源全部失败或推送报错时作业失败。

公开仓库连续60天无活动可能自动停用定时任务，需按GitHub页面提示重新启用。不要用无意义提交规避。免费公共标准runner的适用条件以GitHub当前条款为准；本仓库没有购买服务。

官方说明：
- https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- https://docs.github.com/en/billing/concepts/product-billing/github-actions
