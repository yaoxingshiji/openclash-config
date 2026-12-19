# OpenClash 启动选择

保留自己的节点订阅。以下两种方式选一种。都无需改 DNS、TUN 或防火墙。已保存的选项可能优先，升级后先查看实际选择。

## 保留 DIRECT 最左

使用原有 [Cash-All-OpenClash.ini](../Cash-All-OpenClash.ini) 做订阅转换。支持覆写模块和 Mihomo `default-selected` 时，在 OpenClash 运行状态页打开「覆写模块」，添加本地模块，复制 [Defaults.ini](Defaults.ini) 全文（含首行），限定到对应配置，保存、启用后重启插件。远程模块链接如下。

```text
https://raw.githubusercontent.com/yaoxingshiji/openclash-config/main/openclash/Defaults.ini
```

模块仅向指定分组设置默认选择和健康检查参数，启用选择及 Fake-IP 映射缓存。检查最终 YAML 中的 `proxy-groups`，确认 27 个非国内业务组为 `default-selected: 所有-手动`，国内组首项 DIRECT，10 个测速组 `lazy: true`、`timeout: 5000`（毫秒）。300 秒间隔和 100 ms 公差由转换模板提供。旧版不支持时用下方模板。原 INI 单独安装时仍以 DIRECT 开头。

## 兼容版，免覆写

直接把下面这个链接用于订阅转换的「自定义模板 URL」。只调整选项顺序，国内首项 DIRECT，其余业务首项「所有-手动」。无需叠加上面的模块。

```text
https://raw.githubusercontent.com/yaoxingshiji/openclash-config/main/openclash/AutoStart.ini
```

两种方式都要在「所有-手动」中确认自己想用的节点。空池保留 REJECT。曾经手选 DIRECT 的业务不会强制清空。恢复原布局可停用模块、换回原模板并重新转换。

参考 [Mihomo 代理组](https://wiki.metacubex.one/config/proxy-groups/) · [OpenClash 覆写格式](https://github.com/vernesong/OpenClash/blob/master/.github/skills/openclash-user-guide/16-overwrite-module-format.md)
