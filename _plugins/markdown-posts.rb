# frozen_string_literal: true
#
# Makes plain Markdown files work as posts with as little setup as possible.
#
# For every post in _posts it:
#   1. Uses the first "# Heading" as the title when the front matter has no
#      title, and removes that heading from the body (the layout shows it).
#   2. Removes an italic date line such as "*15 December 2026*" right after
#      the heading (the date comes from the file name).
#   3. Turns ```math fenced blocks into $$ ... $$ and switches math on
#      whenever the post contains $$ blocks.
#   4. Rewrites relative image links, e.g. ![x](diagram.png), to
#      /assets/img/posts/<post-slug>/diagram.png
#
# A post file still needs the date in its name (YYYY-MM-DD-title.md) and a
# front matter block at the top, which can be empty:
#   ---
#   ---

Jekyll::Hooks.register :site, :post_read do |site|
  site.posts.docs.each do |post|
    body = post.content.to_s
    slug = post.data["slug"] || File.basename(post.basename_without_ext).sub(/\A\d{4}-\d{2}-\d{2}-/, "")
    derived_title = Jekyll::Utils.titleize_slug(slug)

    h1 = body.match(/\A\s*#\s+(.+?)\s*#*\s*\n/)
    if h1
      explicit = post.data["title"] && post.data["title"] != derived_title
      heading = h1[1].strip
      if !explicit || post.data["title"].to_s.strip.casecmp?(heading)
        post.data["title"] = heading unless explicit
        body = body.sub(h1[0], "")
        body = body.sub(/\A\s*[*_][^*_\n]{3,40}[*_]\s*\n/, "")
      end
    end

    if body.include?("```math")
      body = body.gsub(/```math[ \t]*\n(.*?)\n[ \t]*```/m) { "$$\n#{Regexp.last_match(1).strip}\n$$" }
    end
    post.data["math"] = true if post.data["math"].nil? && body.include?("$$")

    body = body.gsub(/!\[([^\]]*)\]\((?!https?:|\/|#|data:)([^)\s]+)\)/) do
      "![#{Regexp.last_match(1)}](/assets/img/posts/#{slug}/#{Regexp.last_match(2)})"
    end

    post.content = body
  end
end
