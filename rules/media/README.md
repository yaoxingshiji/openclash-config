# 流媒体域名表

这三个列表由 [blackmatrix7/ios_rule_script 的 Clash 规则](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Clash) 中对应的 Disney、Netflix、HBO 列表筛选，来源链接见各文件顶部。原作者 blackmatrix7，修改于 2026-12-19，按上游 [GPL v2](LICENSE) 提供。这些纯文本就是修改用的源文件。

仅保留域名和域名后缀。去掉整段 IP、通用关键词、共享 AWS 地区和 API Gateway 后缀、通用 Cookie 和统计服务，保留 Disney 专属的精确子域与 Netflix 的 fast.com。客户端共用，更新这些表后须复查相关业务。只提供 IP 的播放设备、依赖原进程规则或共享云主机的请求可能落到其他分组。需要补充时先看连接记录，只添加经核实的服务主机名。
