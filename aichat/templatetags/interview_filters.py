from django import template

register = template.Library()

@register.filter
def get_item(lst, index):
    """获取列表中的指定索引项"""
    try:
        return lst[index]
    except (IndexError, TypeError):
        return None

@register.filter
def pprint(obj):
    """格式化打印对象"""
    import json
    try:
        if isinstance(obj, dict):
            return json.dumps(obj, ensure_ascii=False, indent=2)
        else:
            return str(obj)
    except:
        return str(obj)

