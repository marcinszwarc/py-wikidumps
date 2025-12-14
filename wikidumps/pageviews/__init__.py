from datetime import datetime
from .dumpreader import getPageViewData, intersectRowWithDateRange

def getViewsForArticle(title: str, project: str, start: datetime, end: datetime) -> int:
    key = (title, project, start, end)
    result = getViewsForArticles([key])
    return result.get(key, 0)


def getViewsForArticles(pages: list[tuple[str, str, datetime, datetime]]) -> dict[tuple[str, str, datetime, datetime], int]:
    if len(pages) == 0:
        return {}
    
    checkedArticles: dict[tuple[str, str], list[tuple[datetime, datetime]]] = {}
    for title, project, start, end in pages:
        if (title, project) not in checkedArticles:
            checkedArticles[(title, project)] = []
        checkedArticles[(title, project)].append((start, end))
    articleViews: dict[tuple[str, str, datetime, datetime], int] = {
        row: 0 for row in pages
    }

    startDate = min(start for _, _, start, _ in pages)
    endDate = max(end for _, _, _, end in pages)

    for row in getPageViewData(startDate, endDate):
        rowStart, rowEnd, pageTitle, wiki, views, viewsPartitioned = row
        if (pageTitle, wiki) not in checkedArticles:
            continue
        
        for articleStart, articleEnd in checkedArticles[(pageTitle, wiki)]:
            intersectedViews = intersectRowWithDateRange(articleStart, articleEnd, row)
            articleViews[(pageTitle, wiki, articleStart, articleEnd)] += intersectedViews

    return articleViews
