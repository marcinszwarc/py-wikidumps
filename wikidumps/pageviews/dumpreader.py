import bz2
from datetime import datetime, timedelta
import os.path
from typing import Generator

DUMP_DIR = '/public/dumps/public/other/pageview_complete'

def _getDailyFilePath(date: datetime) -> str:
    return os.path.join(
        DUMP_DIR,
        str(date.year),
        f"{date.year:04d}-{date.month:02d}",
        f"pageviews-{date.year:04d}{date.month:02d}{date.day:02d}-user.bz2"
    )


def getPageViewData(start: datetime, end: datetime) -> Generator[tuple[datetime, datetime, str, str, int, str]]:
    '''
    Opens pageview dumps for the given date range and yields data lines.
    
    :param start: The start datetime for the dump reading.
    :param end: The end datetime for the dump reading.
    :return: A generator yielding tuples of (start datetime for record, end datetime for record, wiki, page title, views, views partitioned by hour).
    '''
    start = start.replace(hour=0, minute=0, second=0, microsecond=0)
    end = end.replace(hour=23, minute=59, second=59, microsecond=999999)

    while start <= end:
        filePath = _getDailyFilePath(start)
        fileEnd = start.replace(hour=23, minute=59, second=59, microsecond=999999)
        if os.path.isfile(filePath):
            with bz2.open(filePath, 'rt', encoding='utf-8') as file:
                for line in file:
                    if type(line) is bytes:
                        line = line.decode('utf-8')
                    parts = str(line).strip().split(' ')
                    if len(parts) < 6:
                        continue

                    wiki = parts[0]
                    pageTitle = parts[1]
                    views = int(parts[4])
                    viewsPartitioned = parts[5]

                    yield (start, fileEnd, pageTitle, wiki, views, viewsPartitioned)
        start += timedelta(days=1)


def intersectRowWithDateRange(start: datetime, end: datetime, row: tuple[datetime, datetime, str, str, int, str]) -> int:
    '''
    Calculates the number of views for a given row, which fall between the specified start and end datetimes.
    
    :param start: The start datetime for the intersection check.
    :param end: The end datetime for the intersection check.
    :param row: A tuple representing a pageview record.
    :return: Number of views from the row that fall within the specified date range.
    '''
    rowStart, rowEnd, _, _, views, viewsPartitioned = row
    # If the row is full inside or outside the range, return accordingly 0 or total views
    if rowEnd < start or rowStart > end:
        return 0
    if rowStart >= start and rowEnd <= end:
        return views
    
    # Otherwise, we have to intersect the higher-resolution data,
    # which has a format like "A1C5E14F6", where each letter represents an hour (A=0, B=1, ..., X=23)
    totalViews = 0
    hourlyViews = _parsePartitionedViews(viewsPartitioned)
    for hourIndex in range(24):
        hourStart = rowStart + timedelta(hours=hourIndex)
        hourEnd = hourStart + timedelta(hours=1) - timedelta(microseconds=1)
        if hourEnd < start or hourStart > end:
            continue
        if hourStart >= start and hourEnd <= end:
            totalViews += hourlyViews.get(hourIndex, 0)
            continue

        # Partial hour - interpolate values
        fullHourViews = hourlyViews.get(hourIndex, 0)
        if fullHourViews == 0:
            continue

        hourViews = fullHourViews
        if hourStart < start < hourEnd:
            skippedFraction = (start - hourStart).total_seconds() / 3600.0
            hourViews -= fullHourViews * skippedFraction
        if hourStart < end < hourEnd:
            skippedFraction = (hourEnd - end).total_seconds() / 3600.0
            hourViews -= fullHourViews * skippedFraction

        totalViews += round(hourViews)
    return totalViews


def _parsePartitionedViews(viewsPartitioned: str) -> dict[int, int]:
    '''
    Parses the partitioned views string into a dictionary mapping hour/day indices to view counts.
    
    :param viewsPartitioned: The partitioned views string.
    :return: Dictionary mapping hour indices (0-23) or day indices (0-30) to view counts.
    '''
    result = {}
    currHour = None
    hourViews = 0
    for c in viewsPartitioned:
        if c.isdigit():
            hourViews = 10 * hourViews + int(c)
        else:
            if currHour is not None:
                result[currHour] = hourViews
            currHour = ord(c) - ord('A')
            hourViews = 0
    if currHour is not None:
        result[currHour] = hourViews
    return result
