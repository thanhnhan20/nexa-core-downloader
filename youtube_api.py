import yt_dlp


class YouTubeAPI:

    @staticmethod
    def get_video_info(url):
        try:
            ydl_opts = {'quiet': True, 'no_warnings': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            duration = info.get('duration', 0)
            minutes = duration // 60
            seconds = duration % 60

            return {
                'title': info.get('title', 'N/A'),
                'uploader': info.get('uploader', 'N/A'),
                'duration': f"{minutes}:{seconds:02d}",
                'duration_seconds': duration,
                'views': info.get('view_count', 0) or 0,
                'likes': info.get('like_count', 0) or 0,
                'formats': YouTubeAPI._get_formats_list(info),
            }
        except Exception as e:
            raise Exception(f"Không thể lấy thông tin video: {str(e)}")

    @staticmethod
    def _get_formats_list(info):
        raw_formats = info.get('formats', [])

        # Có audio stream riêng không?
        has_separate_audio = any(
            f.get('vcodec', 'none') == 'none' and f.get('acodec', 'none') != 'none'
            for f in raw_formats
        )

        # Lấy tất cả video format có height hợp lệ
        video_formats = [
            f for f in raw_formats
            if f.get('vcodec', 'none') != 'none'
            and f.get('height') and f.get('height', 0) > 0
        ]

        # Group theo height — giữ format bitrate CAO NHẤT cho mỗi height
        # Không phân biệt has_audio ở bước này để tránh bỏ sót resolution
        best_per_height = {}
        for f in video_formats:
            height = f.get('height')
            tbr = f.get('tbr') or f.get('vbr') or 0
            if height not in best_per_height:
                best_per_height[height] = f
            else:
                existing_tbr = best_per_height[height].get('tbr') or best_per_height[height].get('vbr') or 0
                if tbr > existing_tbr:
                    best_per_height[height] = f

        # Xây danh sách format theo thứ tự cao → thấp
        formats = []
        for height in sorted(best_per_height.keys(), reverse=True):
            f = best_per_height[height]
            has_audio = f.get('acodec', 'none') != 'none'

            if has_audio:
                # Format tự có audio, không cần FFmpeg
                fmt = YouTubeAPI._build_format_entry(f, needs_merge=False)
            elif has_separate_audio:
                # Video-only + ghép bestaudio (cần FFmpeg)
                fmt = YouTubeAPI._build_format_entry(f, needs_merge=True)
            else:
                # Không có audio nào cả — vẫn hiện nhưng báo không có tiếng
                fmt = YouTubeAPI._build_format_entry(f, needs_merge=False)

            formats.append(fmt)

        return formats

    @staticmethod
    def _build_format_entry(f, needs_merge):
        height    = f.get('height')
        vcodec    = f.get('vcodec', 'unknown')
        acodec    = f.get('acodec', 'none')
        fmt_id    = f.get('format_id')
        has_audio = acodec != 'none'

        # Label chất lượng — chỉ hiện số p, không kèm fps/codec
        if height >= 2160:
            quality_label = "4K (2160p)"
        elif height >= 1440:
            quality_label = "2K (1440p)"
        elif height >= 1080:
            quality_label = "1080p"
        elif height >= 720:
            quality_label = "720p"
        elif height >= 480:
            quality_label = "480p"
        elif height >= 360:
            quality_label = "360p"
        elif height >= 240:
            quality_label = "240p"
        else:
            quality_label = f"{height}p"

        if needs_merge:
            audio_tag      = "(cần FFmpeg)"
            format_string  = f"{fmt_id}+bestaudio[ext=m4a]/bestaudio/best"
        elif has_audio:
            audio_tag      = ""
            format_string  = fmt_id
        else:
            audio_tag      = "(không có tiếng)"
            format_string  = fmt_id

        display_name = quality_label if not audio_tag else f"{quality_label}  {audio_tag}"

        return {
            'display_name':  display_name,
            'format_id':     fmt_id,
            'format_string': format_string,
            'height':        height,
            'fps':           f.get('fps'),
            'vcodec':        vcodec,
            'acodec':        acodec,
            'tbr':           f.get('tbr') or f.get('vbr') or 0,
            'filesize':      f.get('filesize') or 0,
            'ext':           f.get('ext', 'mp4'),
            'has_audio':     has_audio,
            'needs_merge':   needs_merge,
        }