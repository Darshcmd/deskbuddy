package org.deskbuddy.app;

import android.Manifest;
import android.content.ContentUris;
import android.content.Context;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.net.Uri;
import android.provider.CalendarContract.Attendees;
import android.provider.CalendarContract.Instances;
import java.util.TimeZone;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** The tablet's own calendar, read only: what is on in the next hours, for the page. It never leaves the tablet. */
class Calendar {
    static final String[] COLUMNS = { Instances.TITLE, Instances.BEGIN, Instances.END, Instances.ALL_DAY, Instances.EVENT_LOCATION, Instances.DISPLAY_COLOR };

    static boolean allowed(Context c) { return c.checkSelfPermission(Manifest.permission.READ_CALENDAR) == PackageManager.PERMISSION_GRANTED; }

    static String events(Context c, int hours) {
        JSONArray out = new JSONArray();
        if (!allowed(c)) return out.toString();
        long now = System.currentTimeMillis(), until = now + Math.max(1, Math.min(168, hours)) * 3600000L;
        Uri.Builder range = Instances.CONTENT_URI.buildUpon();
        ContentUris.appendId(range, now);
        ContentUris.appendId(range, until);
        String mine = Instances.VISIBLE + "=1 AND " + Instances.SELF_ATTENDEE_STATUS + "!=" + Attendees.ATTENDEE_STATUS_DECLINED;
        try (Cursor q = c.getContentResolver().query(range.build(), COLUMNS, mine, null, Instances.BEGIN + " ASC")) {
            while (q != null && q.moveToNext() && out.length() < 20) {
                boolean allDay = q.getInt(3) == 1;
                long start = q.getLong(1), end = q.getLong(2);
                if (allDay) { start -= TimeZone.getDefault().getOffset(start); end -= TimeZone.getDefault().getOffset(end); }  // stored as UTC midnights
                if (end <= now || start >= until) continue;
                String title = q.getString(0), place = q.getString(4);
                out.put(new JSONObject().put("title", title == null || title.isEmpty() ? "Busy" : title).put("start", start).put("end", end)
                    .put("allDay", allDay).put("place", place == null ? "" : place).put("color", String.format("#%06x", q.getInt(5) & 0xffffff)));
            }
        } catch (JSONException | RuntimeException e) { return "[]"; }
        return out.toString();
    }
}
